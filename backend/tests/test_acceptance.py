"""The cases that define "done", each run through the real API without a model key."""

import pytest
from fastapi.testclient import TestClient

from app.config import load_settings
from app.main import create_app


@pytest.fixture
def client(monkeypatch, tmp_path):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    with TestClient(create_app(load_settings())) as test_client:
        yield test_client


def inspect(client, text, order_id="WP-101"):
    response = client.post("/api/inspections", data={"order_id": order_id, "transcript": text})
    body = response.json()
    # Nothing is final until a person decides.
    assert (body["status"], body["decided_at"], body["source"]) == ("proposed", None, "rules")
    return body


def seen(body):
    return [o["type"] for o in body["observations"]], body["item_match"], body["proposed_action"]


@pytest.mark.parametrize(
    "order_id, text, expected",
    [
        ("WP-101", "Item sahi hai, koi defect nahi", ([], "yes", "restock")),
        ("WP-102", "Item sahi hai, collar pe stain hai", (["stain"], "yes", "claim_draft")),
        ("WP-103", "Item sahi hai, tag missing hai", (["missing_tag"], "yes", "claim_draft")),
        ("WP-104", "Wrong colour aaya hai", (["wrong_colour"], "no", "claim_draft")),
        ("WP-105", "hmm dekhte hain", ([], "unsure", "manual_review")),
        ("WP-999", "Item sahi hai, koi defect nahi", ([], "yes", "manual_review")),
    ],
    ids=["clean item", "stain", "missing tag", "wrong colour", "unclear input", "unknown order"],
)
def test_case(client, order_id, text, expected):
    assert seen(inspect(client, text, order_id)) == expected


def test_spoken_correction(client):
    first = inspect(client, "Item sahi hai, collar pe stain hai")
    body = client.post(
        f"/api/inspections/{first['id']}/correct", json={"text": "Stain nahi, dhaaga nikla hai"}
    ).json()
    assert seen(body) == (["loose_thread"], "yes", "manual_review")
    assert body["status"] == "proposed"


def test_repeat_approval(client):
    first = inspect(client, "Item sahi hai, collar pe stain hai")
    url = f"/api/inspections/{first['id']}/decision"
    once = client.post(url, json={"decision": "approve"})
    twice = client.post(url, json={"decision": "approve"})
    assert (once.status_code, twice.status_code) == (200, 200)
    assert once.json() == twice.json()
    assert len(client.get("/api/inspections").json()) == 1
    again = client.post("/api/inspections", data={"order_id": "WP-101", "transcript": "item sahi hai"})
    assert again.status_code == 409
