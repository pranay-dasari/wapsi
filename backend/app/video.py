"""Video evidence: checked, stored on local disk, and never analysed."""

import uuid
from pathlib import Path
from typing import BinaryIO

MAX_BYTES = 50 * 1024 * 1024

# Declared content type -> (file extension, how a real file of that type starts)
TYPES = {
    "video/webm": ("webm", lambda head: head.startswith(b"\x1a\x45\xdf\xa3")),
    "video/mp4": ("mp4", lambda head: head[4:8] == b"ftyp"),
    "video/quicktime": ("mov", lambda head: head[4:8] in (b"ftyp", b"moov", b"mdat", b"wide")),
}


class VideoRefused(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status
        self.message = message


def save_video(stream: BinaryIO, content_type: str | None, folder: Path) -> str:
    """Store the upload under a new random name and return that name."""
    kind = (content_type or "").split(";")[0].strip().lower()
    if kind not in TYPES:
        raise VideoRefused(415, "The video must be WebM, MP4 or MOV.")
    extension, looks_right = TYPES[kind]

    head = stream.read(64 * 1024)
    if not looks_right(head[:16]):
        raise VideoRefused(415, "The file is empty or is not the video type it claims to be.")

    folder.mkdir(parents=True, exist_ok=True)
    name = f"{uuid.uuid4().hex}.{extension}"  # never the uploaded file name
    path = folder / name
    size = 0
    try:
        with path.open("wb") as target:
            chunk = head
            while chunk:
                size += len(chunk)
                if size > MAX_BYTES:
                    raise VideoRefused(413, "The video is larger than 50 MB.")
                target.write(chunk)
                chunk = stream.read(64 * 1024)
    except BaseException:
        path.unlink(missing_ok=True)
        raise
    return name


def media_type(name: str) -> str:
    extension = name.rsplit(".", 1)[-1]
    return next(kind for kind, (ext, _) in TYPES.items() if ext == extension)
