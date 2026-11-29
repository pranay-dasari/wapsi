"""FastAPI app: the JSON API plus the built React screen, on one port."""

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from .config import Settings, load_settings


class Health(BaseModel):
    status: str
    key_set: bool


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or load_settings()
    app = FastAPI(title="WAPSI")

    @app.get("/api/health")
    def health() -> Health:
        # Reports only whether a key exists. The key itself is never returned.
        return Health(status="ok", key_set=settings.key_set)

    # Mounted last so that /api routes take priority.
    if settings.static_dir.is_dir():
        app.mount("/", StaticFiles(directory=settings.static_dir, html=True), name="web")

    return app


app = create_app()
