import pytest


@pytest.fixture(autouse=True)
def no_model_by_default(monkeypatch):
    for name in ("LLM_BASE_URL", "LLM_API_KEY", "LLM_MODEL"):
        monkeypatch.delenv(name, raising=False)
