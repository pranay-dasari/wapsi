"""SQLite storage. One short-lived connection per operation."""

import json
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from .models import Action, Inspection, ItemMatch, Observation, Order, Source
from .orders import SAMPLE_ORDERS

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
    reason          TEXT
);

-- The database itself refuses a second approved inspection for one order.
CREATE UNIQUE INDEX IF NOT EXISTS one_approval_per_order
    ON inspections (order_id) WHERE status = 'approved';
"""


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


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
            if "reason" not in columns:  # database made before step 3
                db.execute("ALTER TABLE inspections ADD COLUMN reason TEXT")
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

    def create_proposal(
        self,
        order_id: str,
        transcript: str,
        observations: list[Observation],
        item_match: ItemMatch,
        proposed_action: Action,
        reason: str,
        source: Source,
    ) -> Inspection:
        with self.connect() as db:
            cursor = db.execute(
                "INSERT INTO inspections (order_id, transcript, observations, item_match, "
                "proposed_action, reason, source, status, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, 'proposed', ?)",
                (
                    order_id,
                    transcript,
                    json.dumps([item.model_dump() for item in observations]),
                    item_match,
                    proposed_action,
                    reason,
                    source,
                    now(),
                ),
            )
            row = db.execute("SELECT * FROM inspections WHERE id = ?", (cursor.lastrowid,)).fetchone()
        return _inspection(row)


def _inspection(row: sqlite3.Row) -> Inspection:
    data = dict(row)
    data["observations"] = json.loads(data["observations"])
    return Inspection(**data)
