import sqlite3

import pytest
from fastapi.testclient import TestClient

from app.config import load_settings
from app.correction import apply_correction
from app.main import create_app
from app.parser import parse
from app.rules import decide

CLAIM, RESTOCK, REVIEW = "claim_draft", "restock", "manual_review"


# (first words, correction, observation types, item match, action)
CASES = [
    ("item sahi hai, collar pe stain hai", "Stain nahi, dhaaga nikla hai", {"loose_thread"}, "yes", REVIEW),
    ("item sahi hai, collar pe stain hai", "stain nahi hai", set(), "yes", RESTOCK),
    ("Collar pe stain hai, tag missing hai", "item sahi hai", {"stain", "missing_tag"}, "yes", CLAIM),
    ("item sahi hai, tag missing hai", "tag hai", set(), "yes", RESTOCK),
    ("item sahi hai, stain hai", "tag bhi missing hai", {"stain", "missing_tag"}, "yes", CLAIM),
    ("galat item aaya hai", "nahi, item sahi hai", set(), "yes", RESTOCK),
    ("item sahi hai", "colour galat hai", {"wrong_colour"}, "no", CLAIM),
    ("colour galat hai", "colour sahi hai", set(), "unsure", REVIEW),
    ("item sahi hai, shayad daag hai", "daag nahi hai", set(), "yes", RESTOCK),
    ("item sahi hai, shayad daag hai", "haan daag hai", {"stain"}, "yes", CLAIM),
    ("item sahi hai, shayad daag hai", "tag hai", set(), "yes", REVIEW),
    ("item sahi hai, stain hai, button toota hai", "sab theek hai", set(), "yes", RESTOCK),
    ("item sahi hai, stain hai", "shayad tag missing hai", {"stain"}, "yes", REVIEW),
]


@pytest.mark.parametrize("first, correction, kinds, match, action", CASES)
def test_correction(first, correction, kinds, match, action):
    reading, understood = apply_correction(parse(first), correction)
    assert understood
    assert {o.type for o in reading.observations} == kinds
    assert reading.item_match == match
    assert decide(reading, order_known=True).action == action


# What Chrome tends to write for Hinglish when the language is set to Hindi.
@pytest.mark.parametrize(
    "text, kinds, match",
    [
        ("आइटम सही है कॉलर पे स्टेन है टैग मिसिंग है", {"stain", "missing_tag"}, "yes"),
        ("सेम आइटम है नो डैमेज", set(), "yes"),
        ("रॉन्ग कलर आया है", {"wrong_colour"}, "no"),
        ("आइटम सही है स्टेन नहीं है धागा निकला है", {"loose_thread"}, "yes"),
    ],
)
def test_english_words_written_in_devanagari(text, kinds, match):
    reading = parse(text)
    assert {o.type for o in reading.observations} == kinds
    assert reading.item_match == match


@pytest.fixture
def client(monkeypatch, tmp_path):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    with TestClient(create_app(load_settings())) as test_client:
        yield test_client


def propose(client, text="item sahi hai, collar pe stain hai"):
    return client.post("/api/inspections", data={"order_id": "WP-101", "transcript": text}).json()


def correct(client, inspection_id, text):
    return client.post(f"/api/inspections/{inspection_id}/correct", json={"text": text})


def test_api_correction_updates_the_same_record(client):
    first = propose(client)
    body = correct(client, first["id"], "Stain nahi, dhaaga nikla hai").json()
    assert body["id"] == first["id"]
    assert body["status"] == "proposed"
    assert body["transcript"] == first["transcript"]
    assert body["corrections"] == ["Stain nahi, dhaaga nikla hai"]
    assert body["observations"] == [{"type": "loose_thread", "location": None}]
    assert len(client.get("/api/inspections").json()) == 1


def test_second_correction_builds_on_the_first(client):
    first = propose(client)
    correct(client, first["id"], "tag bhi missing hai")
    body = correct(client, first["id"], "stain nahi hai").json()
    assert [o["type"] for o in body["observations"]] == ["missing_tag"]
    assert len(body["corrections"]) == 2


def test_unclear_correction_keeps_findings_but_needs_review(client):
    first = propose(client)
    body = correct(client, first["id"], "umm hello").json()
    assert body["observations"] == first["observations"]
    assert body["proposed_action"] == REVIEW
    assert "not understood" in body["reason"]
    # A clear correction afterwards recovers.
    assert correct(client, first["id"], "collar pe daag hai").json()["proposed_action"] == CLAIM


@pytest.mark.parametrize("status", ["approved", "rejected"])
def test_decided_records_cannot_be_corrected(client, tmp_path, status):
    first = propose(client)
    with sqlite3.connect(tmp_path / "wapsi.db") as db:
        db.execute("UPDATE inspections SET status = ? WHERE id = ?", (status, first["id"]))
    assert correct(client, first["id"], "stain nahi hai").status_code == 409


def test_correction_of_missing_record_or_empty_text(client):
    assert correct(client, 999, "stain nahi hai").status_code == 404
    first = propose(client)
    assert correct(client, first["id"], "   ").status_code == 422
