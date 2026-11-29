"""Settings read from the environment. Every value is optional."""

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    llm_base_url: str
    llm_api_key: str
    llm_model: str
    data_dir: Path
    static_dir: Path

    @property
    def key_set(self) -> bool:
        return bool(self.llm_api_key)

    @property
    def model_ready(self) -> bool:
        return all((self.llm_base_url, self.llm_api_key, self.llm_model))

    @property
    def video_dir(self) -> Path:
        return self.data_dir / "videos"


def load_settings() -> Settings:
    root = Path(__file__).resolve().parents[2]

    def env(name: str, default: str = "") -> str:
        return os.environ.get(name, "").strip() or default

    return Settings(
        llm_base_url=env("LLM_BASE_URL"),
        llm_api_key=env("LLM_API_KEY"),
        llm_model=env("LLM_MODEL"),
        data_dir=Path(env("DATA_DIR", str(root / "data"))),
        static_dir=Path(env("STATIC_DIR", str(root / "frontend" / "dist"))),
    )
