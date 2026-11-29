import sqlite3

import pytest
from fastapi.testclient import TestClient

from app.config import load_settings
from app.main import create_app


@pytest.fixture
def make_client(monkeypatch, tmp_path):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    return lambda: TestClient(create_app(load_settings()))


@pytest.fixture
def client(make_client):
    with make_client() as test_client:
        yield test_client


def save(client, order_id="WP-101", transcript="Collar pe stain hai"):
    return client.post("/api/inspections", json={"order_id": order_id, "transcript": transcript})


def test_five_sample_orders(client):
    orders = client.get("/api/orders").json()
    assert [o["id"] for o in orders] == ["WP-101", "WP-102", "WP-103", "WP-104", "WP-105"]
    assert set(orders[0]) == {"id", "product", "colour", "size", "sku"}


def test_new_inspection_is_only_a_draft(client):
    response = save(client)
    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "draft"
    # Nothing has analysed it, so nothing may look like a result.
    assert body["item_match"] is None
    assert body["proposed_action"] is None
    assert body["source"] is None
    assert body["decided_at"] is None
    assert body["observations"] == []


def test_history_is_newest_first(client):
    save(client, transcript="pehla")
    save(client, transcript="doosra")
    assert [i["transcript"] for i in client.get("/api/inspections").json()] == ["doosra", "pehla"]


@pytest.mark.parametrize("typed", ["wp101", "WP 101", " wp-101 "])
def test_typed_order_id_is_normalised(client, typed):
    assert save(client, order_id=typed).json()["order_id"] == "WP-101"


def test_unknown_order_is_still_recorded(client):
    response = save(client, order_id="ZZ-9")
    assert response.status_code == 201
    assert response.json()["order_id"] == "ZZ-9"


def test_devanagari_transcript_round_trips(client):
    text = "कॉलर पर दाग है"
    save(client, transcript=text)
    assert client.get("/api/inspections").json()[0]["transcript"] == text


@pytest.mark.parametrize(
    "payload",
    [
        {"order_id": "WP-101", "transcript": "   "},
        {"order_id": "", "transcript": "ok"},
        {"order_id": "WP-101", "transcript": "x" * 2001},
        {"order_id": "WP-101"},
    ],
)
def test_bad_input_is_rejected(client, payload):
    assert client.post("/api/inspections", json=payload).status_code == 422
    assert client.get("/api/inspections").json() == []


def test_records_survive_a_restart(make_client):
    with make_client() as first:
        save(first)
    with make_client() as second:
        assert len(second.get("/api/inspections").json()) == 1
        assert len(second.get("/api/orders").json()) == 5


def test_database_refuses_a_second_approval(client, tmp_path):
    save(client)
    save(client)
    connection = sqlite3.connect(tmp_path / "wapsi.db")
    connection.execute("UPDATE inspections SET status = 'approved' WHERE id = 1")
    with pytest.raises(sqlite3.IntegrityError):
        connection.execute("UPDATE inspections SET status = 'approved' WHERE id = 2")
    connection.close()
