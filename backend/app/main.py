"""FastAPI app: the JSON API plus the built React screen, on one port."""

from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from .config import Settings, load_settings
from .correction import apply_correction
from .db import Database
from .models import Correction, Inspection, NewInspection, Order
from .orders import normalise_order_id
from .parser import parse
from .rules import Decision, decide


class Health(BaseModel):
    status: str
    key_set: bool


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or load_settings()
    db = Database(settings.data_dir)

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        db.init()
        yield

    app = FastAPI(title="WAPSI", lifespan=lifespan)

    @app.get("/api/health")
    def health() -> Health:
        # Reports only whether a key exists. The key itself is never returned.
        return Health(status="ok", key_set=settings.key_set)

    @app.get("/api/orders")
    def orders() -> list[Order]:
        return db.list_orders()

    @app.get("/api/inspections")
    def inspections() -> list[Inspection]:
        return db.list_inspections()

    def refuse_if_approved(order_id: str) -> None:
        approved = db.approved_inspection_id(order_id)
        if approved is not None:
            raise HTTPException(409, f"Order {order_id} already has an approved inspection (#{approved}).")

    @app.post("/api/inspections", status_code=201)
    def new_inspection(body: NewInspection) -> Inspection:
        order_id = normalise_order_id(body.order_id)
        refuse_if_approved(order_id)
        reading = parse(body.transcript)
        decision = decide(reading, order_known=db.has_order(order_id))
        # A proposal only. Nothing is final until a person approves it.
        return db.create_proposal(
            order_id, body.transcript, reading, decision.action, decision.reason, source="rules"
        )

    @app.post("/api/inspections/{inspection_id}/correct")
    def correct(inspection_id: int, body: Correction) -> Inspection:
        found = db.get_inspection(inspection_id)
        if found is None:
            raise HTTPException(404, "No such inspection.")
        record, previous = found
        if record.status != "proposed":
            raise HTTPException(409, "Only a proposal that is not yet decided can be corrected.")
        refuse_if_approved(record.order_id)

        reading, understood = apply_correction(previous, body.text)
        decision = decide(reading, order_known=db.has_order(record.order_id))
        if not understood:
            # Keep what was recorded, but do not let an unclear correction pass.
            decision = Decision("manual_review", "The correction was not understood. Say it again.")
        updated = db.update_proposal(
            inspection_id, reading, decision.action, decision.reason, [*record.corrections, body.text]
        )
        if updated is None:
            raise HTTPException(409, "This inspection was decided while you were correcting it.")
        return updated

    # Mounted last so that /api routes take priority.
    if settings.static_dir.is_dir():
        app.mount("/", StaticFiles(directory=settings.static_dir, html=True), name="web")

    return app


app = create_app()
