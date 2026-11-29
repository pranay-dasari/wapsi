from fastapi.testclient import TestClient

from app.config import load_settings
from app.main import create_app


def client(monkeypatch, key: str | None) -> TestClient:
    if key is None:
        monkeypatch.delenv("LLM_API_KEY", raising=False)
    else:
        monkeypatch.setenv("LLM_API_KEY", key)
    return TestClient(create_app(load_settings()))


def test_health_without_key(monkeypatch):
    body = client(monkeypatch, None).get("/api/health").json()
    assert body == {"status": "ok", "key_set": False, "model_ready": False}


def test_blank_key_counts_as_not_set(monkeypatch):
    assert client(monkeypatch, "   ").get("/api/health").json()["key_set"] is False


def test_health_never_returns_the_key(monkeypatch):
    response = client(monkeypatch, "test-key-not-real").get("/api/health")
    assert response.json()["key_set"] is True
    assert "test-key-not-real" not in response.text
