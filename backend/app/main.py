"""FastAPI app: the JSON API plus the built React screen, on one port."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from .config import Settings, load_settings
from .db import Database
from .models import Inspection, NewInspection, Order
from .orders import normalise_order_id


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

    @app.post("/api/inspections", status_code=201)
    def new_inspection(body: NewInspection) -> Inspection:
        # Saved as a draft: analysis and approval are separate, later states.
        return db.create_draft(normalise_order_id(body.order_id), body.transcript)

    # Mounted last so that /api routes take priority.
    if settings.static_dir.is_dir():
        app.mount("/", StaticFiles(directory=settings.static_dir, html=True), name="web")

    return app


app = create_app()
