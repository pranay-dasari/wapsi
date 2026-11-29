"""FastAPI app: the JSON API plus the built React screen, on one port."""

from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, StringConstraints

from .analyse import analyse, analyse_correction
from .config import Settings, load_settings
from .db import AlreadyApproved, Database
from .models import Correction, DecisionRequest, Inspection, Order
from .orders import normalise_order_id
from .video import MAX_BYTES, VideoRefused, media_type, save_video

OrderIdText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40)]
TranscriptText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]


class Health(BaseModel):
    status: str
    key_set: bool
    model_ready: bool  # key, base URL and model name are all set


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or load_settings()
    db = Database(settings.data_dir)

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        db.init()
        yield

    app = FastAPI(title="WAPSI", lifespan=lifespan)

    @app.middleware("http")
    async def limit_body(request: Request, call_next):
        # Turn away an oversized upload before reading it. save_video checks the real size too.
        length = request.headers.get("content-length", "")
        if length.isdigit() and int(length) > MAX_BYTES + 1024 * 1024:
            return JSONResponse({"detail": "The video is larger than 50 MB."}, status_code=413)
        return await call_next(request)

    @app.get("/api/health")
    def health() -> Health:
        # Reports only whether a key exists. The key itself is never returned.
        return Health(status="ok", key_set=settings.key_set, model_ready=settings.model_ready)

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
    def new_inspection(
        order_id: Annotated[OrderIdText, Form()],
        transcript: Annotated[TranscriptText, Form()],
        video: Annotated[UploadFile | None, File()] = None,
    ) -> Inspection:
        order_id = normalise_order_id(order_id)
        refuse_if_approved(order_id)
        video_name = None
        if video is not None:
            try:
                video_name = save_video(video.file, video.content_type, settings.video_dir)
            except VideoRefused as refused:
                raise HTTPException(refused.status, refused.message) from refused
        try:
            # Only the words are analysed. The video is just kept.
            result = analyse(settings, transcript, order_known=db.has_order(order_id))
            # A proposal only. Nothing is final until a person approves it.
            return db.create_proposal(
                order_id,
                transcript,
                result.reading,
                result.decision.action,
                result.decision.reason,
                source=result.source,
                video_path=video_name,
            )
        except BaseException:
            if video_name:
                (settings.video_dir / video_name).unlink(missing_ok=True)
            raise

    @app.get("/api/inspections/{inspection_id}/video")
    def evidence(inspection_id: int) -> FileResponse:
        found = db.get_inspection(inspection_id)
        name = found[0].video_path if found else None
        if not name or not (settings.video_dir / name).is_file():
            raise HTTPException(404, "No video for this inspection.")
        return FileResponse(
            settings.video_dir / name,
            media_type=media_type(name),
            headers={"X-Content-Type-Options": "nosniff"},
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

        result = analyse_correction(
            settings, previous, body.text, order_known=db.has_order(record.order_id)
        )
        updated = db.update_proposal(
            inspection_id,
            result.reading,
            result.decision.action,
            result.decision.reason,
            [*record.corrections, body.text],
            result.source,
        )
        if updated is None:
            raise HTTPException(409, "This inspection was decided while you were correcting it.")
        return updated

    @app.post("/api/inspections/{inspection_id}/decision")
    def decision(inspection_id: int, body: DecisionRequest) -> Inspection:
        status = "approved" if body.decision == "approve" else "rejected"
        found = db.get_inspection(inspection_id)
        if found is None:
            raise HTTPException(404, "No such inspection.")
        record = found[0]
        if record.status == "proposed":
            if status == "approved":
                refuse_if_approved(record.order_id)
            try:
                db.decide_inspection(inspection_id, status)
            except AlreadyApproved:
                refuse_if_approved(record.order_id)
            record = db.get_inspection(inspection_id)[0]
        # Repeating the same decision changes nothing and creates nothing.
        if record.status != status:
            if record.status == "draft":
                raise HTTPException(409, "This is an old draft with no proposal to decide.")
            raise HTTPException(409, f"This inspection is already {record.status}.")
        return record

    # Mounted last so that /api routes take priority.
    if settings.static_dir.is_dir():
        app.mount("/", StaticFiles(directory=settings.static_dir, html=True), name="web")

    return app


app = create_app()
