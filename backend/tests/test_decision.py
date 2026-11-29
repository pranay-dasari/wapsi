from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

from app.config import load_settings
from app.main import create_app


@pytest.fixture
def client(monkeypatch, tmp_path):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    with TestClient(create_app(load_settings())) as test_client:
        yield test_client


def propose(client, order_id="WP-101", text="item sahi hai, collar pe stain hai"):
    return client.post("/api/inspections", data={"order_id": order_id, "transcript": text}).json()


def decide(client, inspection_id, decision):
    return client.post(f"/api/inspections/{inspection_id}/decision", json={"decision": decision})


def records(client):
    return client.get("/api/inspections").json()


def test_nothing_is_final_without_a_decision(client):
    first = propose(client)
    client.post(f"/api/inspections/{first['id']}/correct", json={"text": "tag missing hai"})
    assert [(r["status"], r["decided_at"]) for r in records(client)] == [("proposed", None)]


@pytest.mark.parametrize("decision, status", [("approve", "approved"), ("reject", "rejected")])
def test_decision_makes_the_record_final(client, decision, status):
    first = propose(client)
    body = decide(client, first["id"], decision).json()
    assert body["status"] == status
    assert body["decided_at"]
    assert body["proposed_action"] == first["proposed_action"]
    assert records(client)[0]["status"] == status


def test_repeat_approval_changes_and_creates_nothing(client):
    first = propose(client)
    once = decide(client, first["id"], "approve").json()
    twice = decide(client, first["id"], "approve")
    assert twice.status_code == 200
    assert twice.json() == once
    assert len(records(client)) == 1


def test_second_inspection_of_an_approved_order_is_blocked(client):
    first, second = propose(client), propose(client)  # both open at once
    decide(client, first["id"], "approve")
    response = decide(client, second["id"], "approve")
    assert response.status_code == 409
    assert f"already has an approved inspection (#{first['id']})" in response.json()["detail"]
    # It can still be rejected, and no new one can be started.
    assert decide(client, second["id"], "reject").status_code == 200
    again = client.post("/api/inspections", data={"order_id": "WP-101", "transcript": "item sahi hai"})
    assert again.status_code == 409


def test_a_rejected_order_can_be_inspected_again(client):
    decide(client, propose(client)["id"], "reject")
    assert decide(client, propose(client)["id"], "approve").status_code == 200


@pytest.mark.parametrize("first, then", [("approve", "reject"), ("reject", "approve")])
def test_a_decision_cannot_be_reversed(client, first, then):
    record = propose(client)
    decide(client, record["id"], first)
    assert decide(client, record["id"], then).status_code == 409


def test_approvals_at_the_same_moment_give_one_winner(client):
    ids = [propose(client)["id"] for _ in range(6)]
    with ThreadPoolExecutor(6) as pool:
        codes = list(pool.map(lambda i: decide(client, i, "approve").status_code, ids))
    assert sorted(codes) == [200, 409, 409, 409, 409, 409]
    assert sum(r["status"] == "approved" for r in records(client)) == 1


def test_bad_decision_requests(client):
    record = propose(client)
    assert decide(client, 999, "approve").status_code == 404
    assert decide(client, record["id"], "delete").status_code == 422
    assert records(client)[0]["status"] == "proposed"
