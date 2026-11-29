"""The adapter against a fake OpenAI-compatible server on this computer. No real model."""

import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from fastapi.testclient import TestClient

from app import llm
from app.config import load_settings
from app.main import create_app


class FakeModel(ThreadingHTTPServer):
    def __init__(self):
        super().__init__(("127.0.0.1", 0), Handler)
        self.requests = []
        self.status = 200
        self.delay = 0
        self.content = ""

    def answer(self, observations=(), item_match="yes", uncertain=False, understood=True):
        self.content = json.dumps(
            {
                "observations": [{"type": t, "location": None} for t in observations],
                "item_match": item_match,
                "uncertain": uncertain,
                "understood": understood,
            }
        )


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        length = int(self.headers["Content-Length"])
        self.server.requests.append(
            {"path": self.path, "auth": self.headers["Authorization"], "body": json.loads(self.rfile.read(length))}
        )
        time.sleep(self.server.delay)
        reply = json.dumps({"choices": [{"message": {"content": self.server.content}}]}).encode()
        try:
            self.send_response(self.server.status)
            self.end_headers()
            self.wfile.write(reply)
        except (BrokenPipeError, ConnectionResetError):
            pass  # the client gave up waiting

    def log_message(self, *args):
        pass


@pytest.fixture
def model():
    server = FakeModel()
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield server
    server.shutdown()
    server.server_close()


@pytest.fixture
def client(monkeypatch, tmp_path, model):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    monkeypatch.setenv("LLM_BASE_URL", f"http://127.0.0.1:{model.server_address[1]}/v1/")
    monkeypatch.setenv("LLM_API_KEY", "test-key-not-real")
    monkeypatch.setenv("LLM_MODEL", "fake-model")
    with TestClient(create_app(load_settings())) as test_client:
        yield test_client


def post(client, text="item sahi hai, collar pe stain hai", **files):
    return client.post(
        "/api/inspections", data={"order_id": "WP-101", "transcript": text}, files=files or None
    ).json()


def test_model_reading_is_labelled_and_rules_choose_the_action(client, model):
    model.answer(["stain"])
    body = post(client)
    assert body["source"] == "model"
    assert body["proposed_action"] == "claim_draft"
    assert body["status"] == "proposed"  # still needs approval
    request = model.requests[0]
    assert request["path"] == "/v1/chat/completions"
    assert request["auth"] == "Bearer test-key-not-real"
    assert request["body"]["model"] == "fake-model"


def test_only_the_transcript_is_sent_never_the_video(client, model):
    model.answer(["stain"])
    post(client, video=("clip.webm", b"\x1a\x45\xdf\xa3SECRETFRAMES", "video/webm"))
    sent = model.requests[0]["body"]
    assert json.loads(sent["messages"][1]["content"]) == {"text": "item sahi hai, collar pe stain hai"}
    assert "SECRETFRAMES" not in json.dumps(sent)


def test_an_action_suggested_by_the_model_is_ignored(client, model):
    model.content = (
        '```json\n{"observations": [{"type": "stain", "location": "collar"}], "item_match": "unsure",'
        ' "uncertain": false, "understood": true, "proposed_action": "restock", "status": "approved"}\n```'
    )
    body = post(client, "collar pe stain hai")
    assert body["source"] == "model"
    assert body["proposed_action"] == "manual_review"  # match unsure
    assert body["status"] == "proposed"


def test_model_cannot_restock_over_a_defect_the_keywords_hear(client, model):
    model.answer([], "yes")
    assert post(client)["proposed_action"] == "manual_review"


@pytest.mark.parametrize(
    "content",
    [
        "I think it is stained.",
        '{"observations": [{"type": "fraud"}], "item_match": "yes", "uncertain": false, "understood": true}',
        '{"observations": [], "item_match": "maybe", "uncertain": false, "understood": true}',
        '{"item_match": "yes"}',
    ],
)
def test_bad_answer_falls_back_to_rules_and_says_so(client, model, content):
    model.content = content
    body = post(client)
    assert body["source"] == "rules"
    assert body["proposed_action"] == "claim_draft"
    assert "keyword rules were used" in body["reason"]


def test_http_error_falls_back(client, model):
    model.status = 500
    assert post(client)["source"] == "rules"


def test_timeout_falls_back(client, model, monkeypatch):
    monkeypatch.setattr(llm, "TIMEOUT_SECONDS", 0.2)
    model.delay = 1
    model.answer(["stain"])
    assert post(client)["source"] == "rules"


def test_correction_by_model_and_by_fallback(client, model):
    model.answer(["stain"])
    first = post(client)
    url = f"/api/inspections/{first['id']}/correct"

    model.answer(["loose_thread"])
    body = client.post(url, json={"text": "stain nahi, dhaaga nikla hai"}).json()
    assert body["source"] == "model"
    assert [o["type"] for o in body["observations"]] == ["loose_thread"]
    assert json.loads(model.requests[-1]["body"]["messages"][1]["content"])["earlier"]["item_match"] == "yes"

    model.status = 500
    body = client.post(url, json={"text": "dhaaga nahi hai"}).json()
    assert body["source"] == "rules"
    assert body["observations"] == []


def test_key_without_model_name_uses_rules(client, model, monkeypatch, tmp_path):
    monkeypatch.delenv("LLM_MODEL")
    with TestClient(create_app(load_settings())) as other:
        health = other.get("/api/health").json()
        assert (health["key_set"], health["model_ready"]) == (True, False)
        assert post(other)["source"] == "rules"
    assert model.requests == []
