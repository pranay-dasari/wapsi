"""SQLite storage. One short-lived connection per operation."""

import json
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from .models import Action, Inspection, Order, Source, Status
from .orders import SAMPLE_ORDERS
from .parser import ParseResult

SCHEMA = """
CREATE TABLE IF NOT EXISTS orders (
    id      TEXT PRIMARY KEY,
    product TEXT NOT NULL,
    colour  TEXT NOT NULL,
    size    TEXT NOT NULL,
    sku     TEXT NOT NULL
);

-- order_id has no foreign key on purpose: an unknown order is still recorded,
-- so that it can be sent to manual review.
CREATE TABLE IF NOT EXISTS inspections (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id        TEXT NOT NULL,
    transcript      TEXT NOT NULL,
    observations    TEXT NOT NULL DEFAULT '[]',
    item_match      TEXT CHECK (item_match IN ('yes', 'no', 'unsure')),
    proposed_action TEXT CHECK (proposed_action IN ('restock', 'claim_draft', 'manual_review')),
    source          TEXT CHECK (source IN ('model', 'rules')),
    status          TEXT NOT NULL DEFAULT 'draft'
                    CHECK (status IN ('draft', 'proposed', 'approved', 'rejected')),
    video_path      TEXT,
    created_at      TEXT NOT NULL,
    decided_at      TEXT,
    reason          TEXT,
    corrections     TEXT NOT NULL DEFAULT '[]',
    -- Parser state that a later correction builds on. Not returned by the API.
    doubts          TEXT NOT NULL DEFAULT '[]',
    unknown_words   TEXT NOT NULL DEFAULT '[]',
    understood      INTEGER NOT NULL DEFAULT 0
);

-- The database itself refuses a second approved inspection for one order.
CREATE UNIQUE INDEX IF NOT EXISTS one_approval_per_order
    ON inspections (order_id) WHERE status = 'approved';
"""

# Columns added after the first schema, for databases made by an earlier step.
ADDED_COLUMNS = {
    "reason": "TEXT",
    "corrections": "TEXT NOT NULL DEFAULT '[]'",
    "doubts": "TEXT NOT NULL DEFAULT '[]'",
    "unknown_words": "TEXT NOT NULL DEFAULT '[]'",
    "understood": "INTEGER NOT NULL DEFAULT 0",
}


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class AlreadyApproved(Exception):
    """The order already has an approved inspection."""


class Database:
    def __init__(self, data_dir: Path):
        self.path = data_dir / "wapsi.db"

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        try:
            with connection:  # commits on success, rolls back on error
                yield connection
        finally:
            connection.close()

    def init(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            db.executescript(SCHEMA)
            columns = {row["name"] for row in db.execute("PRAGMA table_info(inspections)")}
            for name, kind in ADDED_COLUMNS.items():
                if name not in columns:
                    db.execute(f"ALTER TABLE inspections ADD COLUMN {name} {kind}")
            db.executemany(
                "INSERT OR IGNORE INTO orders (id, product, colour, size, sku) "
                "VALUES (:id, :product, :colour, :size, :sku)",
                SAMPLE_ORDERS,
            )

    def list_orders(self) -> list[Order]:
        with self.connect() as db:
            rows = db.execute("SELECT * FROM orders ORDER BY id").fetchall()
        return [Order(**dict(row)) for row in rows]

    def list_inspections(self) -> list[Inspection]:
        with self.connect() as db:
            rows = db.execute("SELECT * FROM inspections ORDER BY id DESC").fetchall()
        return [_inspection(row) for row in rows]

    def has_order(self, order_id: str) -> bool:
        with self.connect() as db:
            return db.execute("SELECT 1 FROM orders WHERE id = ?", (order_id,)).fetchone() is not None

    def approved_inspection_id(self, order_id: str) -> int | None:
        with self.connect() as db:
            row = db.execute(
                "SELECT id FROM inspections WHERE order_id = ? AND status = 'approved'", (order_id,)
            ).fetchone()
        return row["id"] if row else None

    def get_inspection(self, inspection_id: int) -> tuple[Inspection, ParseResult] | None:
        """The record, plus the reading that a correction builds on."""
        with self.connect() as db:
            row = db.execute("SELECT * FROM inspections WHERE id = ?", (inspection_id,)).fetchone()
        if row is None:
            return None
        record = _inspection(row)
        reading = ParseResult(
            observations=list(record.observations),
            item_match=record.item_match or "unsure",
            doubts=set(json.loads(row["doubts"])),
            unknown_words=json.loads(row["unknown_words"]),
            understood=bool(row["understood"]),
        )
        return record, reading

    def create_proposal(
        self,
        order_id: str,
        transcript: str,
        reading: ParseResult,
        action: Action,
        reason: str,
        source: Source,
        video_path: str | None = None,
    ) -> Inspection:
        values = _proposal_values(reading, action, reason) | {
            "order_id": order_id,
            "transcript": transcript,
            "source": source,
            "video_path": video_path,
            "status": "proposed",
            "created_at": now(),
        }
        columns = ", ".join(values)
        marks = ", ".join(f":{name}" for name in values)
        with self.connect() as db:
            cursor = db.execute(f"INSERT INTO inspections ({columns}) VALUES ({marks})", values)
            row = db.execute("SELECT * FROM inspections WHERE id = ?", (cursor.lastrowid,)).fetchone()
        return _inspection(row)

    def update_proposal(
        self,
        inspection_id: int,
        reading: ParseResult,
        action: Action,
        reason: str,
        corrections: list[str],
        source: Source,
    ) -> Inspection | None:
        """Change a proposal. Returns None if it is no longer open for changes."""
        values = _proposal_values(reading, action, reason) | {
            "corrections": json.dumps(corrections, ensure_ascii=False),
            "source": source,
        }
        assignments = ", ".join(f"{name} = :{name}" for name in values)
        with self.connect() as db:
            cursor = db.execute(
                f"UPDATE inspections SET {assignments} WHERE id = :id AND status = 'proposed'",
                values | {"id": inspection_id},
            )
            if cursor.rowcount == 0:
                return None
            row = db.execute("SELECT * FROM inspections WHERE id = ?", (inspection_id,)).fetchone()
        return _inspection(row)

    def decide_inspection(self, inspection_id: int, status: Status) -> bool:
        """Make a proposal final, in one statement.

        Returns False if it was no longer a proposal. Raises AlreadyApproved if
        another inspection of the same order was approved first.
        """
        try:
            with self.connect() as db:
                cursor = db.execute(
                    "UPDATE inspections SET status = ?, decided_at = ? "
                    "WHERE id = ? AND status = 'proposed'",
                    (status, now(), inspection_id),
                )
                return cursor.rowcount == 1
        except sqlite3.IntegrityError as problem:
            raise AlreadyApproved from problem


def _proposal_values(reading: ParseResult, action: Action, reason: str) -> dict:
    return {
        "observations": json.dumps([item.model_dump() for item in reading.observations]),
        "item_match": reading.item_match,
        "proposed_action": action,
        "reason": reason,
        "doubts": json.dumps(sorted(reading.doubts)),
        "unknown_words": json.dumps(reading.unknown_words, ensure_ascii=False),
        "understood": int(reading.understood),
    }


def _inspection(row: sqlite3.Row) -> Inspection:
    data = dict(row)
    data["observations"] = json.loads(data["observations"])
    data["corrections"] = json.loads(data["corrections"])
    return Inspection(**data)
