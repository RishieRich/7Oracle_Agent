"""Settings. Everything tunable lives in config/, never in code."""

import json
import os
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

import yaml
from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[2]
IST = timezone(timedelta(hours=5, minutes=30))


def now() -> datetime:
    return datetime.now(IST)


@dataclass
class Settings:
    sources: list[dict]
    reader: dict
    models: dict
    pipeline: dict
    out: Path  # data/, docs/ and state/ are written under this folder

    @property
    def data_dir(self) -> Path:
        return self.out / "data"

    @property
    def docs_dir(self) -> Path:
        return self.out / "docs"

    @property
    def state_dir(self) -> Path:
        return self.out / "state"

    @property
    def memory_db(self) -> Path:
        return self.state_dir / "memory.sqlite"

    @property
    def reader_text(self) -> str:
        skip = ", ".join(self.reader.get("skip") or []) or "nothing"
        return f"{self.reader['role']}. Interests: {', '.join(self.reader['interests'])}. Skip: {skip}."


def load_env(path: Path = ROOT / ".env") -> None:
    """Non-empty .env values win over the shell, so a stale system variable cannot shadow them."""
    for key, value in dotenv_values(path).items():
        if value:
            os.environ[key] = value


def _read(name: str):
    text = (ROOT / "config" / name).read_text(encoding="utf-8")
    return json.loads(text) if name.endswith(".json") else yaml.safe_load(text)


def load_settings(out: Path = ROOT) -> Settings:
    return Settings(
        sources=_read("sources.json"),
        reader=_read("reader.yaml"),
        models=_read("models.yaml"),
        pipeline=_read("pipeline.yaml"),
        out=out,
    )
