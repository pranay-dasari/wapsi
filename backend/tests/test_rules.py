import sqlite3

import pytest
from fastapi.testclient import TestClient

from app.config import load_settings
from app.main import create_app
from app.parser import parse
from app.rules import decide

CLAIM, RESTOCK, REVIEW = "claim_draft", "restock", "manual_review"

# (spoken text, observation types, item match, action)
CASES = [
    # clean item
    ("Item sahi hai, koi defect nahi", set(), "yes", RESTOCK),
    ("item sahi hai sab theek hai", set(), "yes", RESTOCK),
    ("Correct item, no damage", set(), "yes", RESTOCK),
    ("It is the same product and there are no stains or tears", set(), "yes", RESTOCK),
    ("सही सामान है, कोई दाग नहीं है", set(), "yes", RESTOCK),
    ("आइटम वही है और सब ठीक है", set(), "yes", RESTOCK),
    # stain
    ("Item sahi hai, collar pe stain hai", {"stain"}, "yes", CLAIM),
    ("same item but there is a stain on the sleeve", {"stain"}, "yes", CLAIM),
    ("आइटम सही है, कॉलर पर दाग है", {"stain"}, "yes", CLAIM),
    ("item sahi hai daag hai", {"stain"}, "yes", CLAIM),
    # tear and missing tag
    ("item sahi hai, kurta phata hua hai", {"tear"}, "yes", CLAIM),
    ("correct product, the tag is missing", {"missing_tag"}, "yes", CLAIM),
    ("item sahi hai tag nahi hai", {"missing_tag"}, "yes", CLAIM),
    ("item sahi hai, no tag", {"missing_tag"}, "yes", CLAIM),
    ("आइटम सही है, टैग गायब है", {"missing_tag"}, "yes", CLAIM),
    # wrong item or colour
    ("Wrong colour aaya hai", {"wrong_colour"}, "no", CLAIM),
    ("item sahi hai lekin colour galat hai", {"wrong_colour"}, "no", CLAIM),
    ("रंग गलत है", {"wrong_colour"}, "no", CLAIM),
    ("galat item aaya hai", {"wrong_item"}, "no", CLAIM),
    ("this is not the same item", {"wrong_item"}, "no", CLAIM),
    ("item match nahi karta", {"wrong_item"}, "no", CLAIM),
    ("size galat hai", {"wrong_item"}, "no", CLAIM),
    # negation
    ("item sahi hai, stain nahi hai", set(), "yes", RESTOCK),
    ("item sahi hai stain nahi hai tag missing hai", {"missing_tag"}, "yes", CLAIM),
    ("item sahi hai stain hai tag nahi hai", {"stain", "missing_tag"}, "yes", CLAIM),
    ("item sahi hai, tag missing nahi hai", set(), "yes", RESTOCK),
    ("correct item, not torn and not stained", set(), "yes", RESTOCK),
    ("correct item, the tag isn't missing", set(), "yes", RESTOCK),
    ("item sahi hai, koi daag ya ched nahi hai", set(), "yes", RESTOCK),
    ("आइटम सही है, दाग नहीं है", set(), "yes", RESTOCK),
    # item match not said: manual review wins, even with defects
    ("Collar pe stain hai, tag missing hai", {"stain", "missing_tag"}, "unsure", REVIEW),
    ("right sleeve pe daag hai", {"stain"}, "unsure", REVIEW),
    ("shirt ke right side pe daag hai", {"stain"}, "unsure", REVIEW),
    # doubt
    ("item sahi hai, shayad daag hai", set(), "yes", REVIEW),
    ("pata nahi item sahi hai ya nahi", set(), "unsure", REVIEW),
    ("पता नहीं", set(), "unsure", REVIEW),
    # problems the claim rules do not cover
    ("item sahi hai, dhaaga nikla hai", {"loose_thread"}, "yes", REVIEW),
    ("item sahi hai, button toota hai", {"other_damage"}, "yes", REVIEW),
    ("item sahi hai, theek nahi hai", {"other_damage"}, "yes", REVIEW),
    # unclear input never becomes a restock
    ("hello testing one two", set(), "unsure", REVIEW),
    ("item sahi hai, zari ukhad rahi", set(), "yes", REVIEW),
    ("item sahi hai lekin size chhota hai", set(), "yes", REVIEW),
    ("item sahi hai, tag nikal gaya", set(), "yes", REVIEW),
    ("item sahi hai silai nahi khuli", set(), "yes", RESTOCK),
]


@pytest.mark.parametrize("text, kinds, match, action", CASES)
def test_reading_and_action(text, kinds, match, action):
    reading = parse(text)
    assert {o.type for o in reading.observations} == kinds
    assert reading.item_match == match
    assert decide(reading, order_known=True).action == action


def test_location_is_picked_up():
    found = parse("Collar pe stain hai").observations[0]
    assert (found.type, found.location) == ("stain", "collar")


def test_unknown_order_goes_to_manual_review():
    assert decide(parse("item sahi hai, koi defect nahi"), order_known=False).action == REVIEW


@pytest.fixture
def client(monkeypatch, tmp_path):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    with TestClient(create_app(load_settings())) as test_client:
        yield test_client


def post(client, order_id, text):
    return client.post("/api/inspections", json={"order_id": order_id, "transcript": text})


def test_api_returns_a_rule_based_proposal(client):
    body = post(client, "WP-101", "item sahi hai, collar pe stain hai").json()
    assert body["status"] == "proposed"
    assert body["source"] == "rules"
    assert body["proposed_action"] == CLAIM
    assert body["observations"] == [{"type": "stain", "location": "collar"}]
    assert body["reason"]


def test_api_unknown_order(client):
    body = post(client, "WP-999", "item sahi hai, koi defect nahi").json()
    assert body["proposed_action"] == REVIEW


def test_approved_order_blocks_another_inspection(client, tmp_path):
    first = post(client, "WP-101", "item sahi hai").json()
    with sqlite3.connect(tmp_path / "wapsi.db") as db:  # the approve button comes in step 6
        db.execute("UPDATE inspections SET status = 'approved' WHERE id = ?", (first["id"],))
    response = post(client, "wp101", "item sahi hai")
    assert response.status_code == 409
    assert "already has an approved inspection" in response.json()["detail"]
    assert len(client.get("/api/inspections").json()) == 1


def test_database_from_step_two_is_upgraded(monkeypatch, tmp_path):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    with TestClient(create_app(load_settings())):
        pass
    with sqlite3.connect(tmp_path / "wapsi.db") as db:
        db.execute("ALTER TABLE inspections DROP COLUMN reason")
    with TestClient(create_app(load_settings())) as upgraded:
        assert post(upgraded, "WP-101", "item sahi hai").status_code == 201
