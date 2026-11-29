import pytest
from fastapi.testclient import TestClient

from app import video
from app.config import load_settings
from app.main import create_app

WEBM = b"\x1a\x45\xdf\xa3" + b"\x00" * 500
MP4 = b"\x00\x00\x00\x18ftypmp42" + b"\x00" * 500


@pytest.fixture
def client(monkeypatch, tmp_path):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    with TestClient(create_app(load_settings())) as test_client:
        yield test_client


def post(client, content, content_type, name="clip.webm", order_id="WP-101"):
    return client.post(
        "/api/inspections",
        data={"order_id": order_id, "transcript": "item sahi hai"},
        files={"video": (name, content, content_type)},
    )


def stored(tmp_path):
    return list((tmp_path / "videos").glob("*"))


@pytest.mark.parametrize(
    "content, content_type",
    [(WEBM, "video/webm"), (WEBM, "video/webm;codecs=vp8,opus"), (MP4, "video/mp4"), (MP4, "video/quicktime")],
)
def test_video_is_saved_and_played_back(client, tmp_path, content, content_type):
    body = post(client, content, content_type).json()
    assert body["video_path"]
    assert [p.name for p in stored(tmp_path)] == [body["video_path"]]
    played = client.get(f"/api/inspections/{body['id']}/video")
    assert played.status_code == 200
    assert played.content == content
    assert played.headers["content-type"].startswith("video/")


def test_uploaded_file_name_is_not_used(client, tmp_path):
    body = post(client, WEBM, "video/webm", name="../../evil.html").json()
    assert body["video_path"].endswith(".webm")
    assert "evil" not in body["video_path"]


@pytest.mark.parametrize(
    "content, content_type",
    [
        (WEBM, "text/html"),
        (b"<script>alert(1)</script>", "video/webm"),
        (b"", "video/mp4"),
        (WEBM, "video/mp4"),
    ],
)
def test_wrong_type_is_refused(client, tmp_path, content, content_type):
    assert post(client, content, content_type).status_code == 415
    assert stored(tmp_path) == []
    assert client.get("/api/inspections").json() == []


def test_too_large_is_refused_and_not_kept(client, tmp_path, monkeypatch):
    monkeypatch.setattr(video, "MAX_BYTES", 100)
    assert post(client, WEBM, "video/webm").status_code == 413
    assert stored(tmp_path) == []
    assert client.get("/api/inspections").json() == []


def test_huge_request_is_turned_away_early(client):
    response = client.post(
        "/api/inspections", content=b"x", headers={"content-length": str(60 * 1024 * 1024)}
    )
    assert response.status_code == 413


def test_video_is_optional(client):
    body = client.post("/api/inspections", data={"order_id": "WP-101", "transcript": "item sahi hai"}).json()
    assert body["video_path"] is None
    assert client.get(f"/api/inspections/{body['id']}/video").status_code == 404


def test_video_stays_after_a_correction(client):
    first = post(client, WEBM, "video/webm").json()
    updated = client.post(f"/api/inspections/{first['id']}/correct", json={"text": "tag missing hai"}).json()
    assert updated["video_path"] == first["video_path"]
