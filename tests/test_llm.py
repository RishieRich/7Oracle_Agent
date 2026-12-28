"""Choosing models: which keys are needed, and when a backup takes over. No network."""

import pytest
from langchain_core.runnables import RunnableLambda

from brief import llm
from brief.config import load_settings
from brief.state import Context

MAIN = {"provider": "groq", "model": "main"}
BACKUP = {"provider": "huggingface", "model": "spare"}


@pytest.fixture(autouse=True)
def no_keys(monkeypatch):
    for name in (name for names in llm.KEYS.values() for name in names):
        monkeypatch.delenv(name, raising=False)


@pytest.mark.spec("M5")
def test_only_main_models_need_a_key():
    local = {"provider": "ollama", "model": "any"}
    assert llm.missing_keys({"a": MAIN | {"backup": BACKUP}, "b": local}) == ["GROQ_API_KEY"]


@pytest.mark.spec("M5")
def test_a_backup_without_a_key_is_ignored(monkeypatch):
    spec = MAIN | {"backup": BACKUP}
    assert llm.usable(spec) == [spec]
    monkeypatch.setenv("HF_TOKEN", "x")
    assert llm.usable(spec) == [spec, BACKUP]


@pytest.mark.parametrize("provider", llm.OPENAI_COMPATIBLE)
def test_compatible_providers_get_their_own_address(provider, monkeypatch):
    monkeypatch.setenv("HF_TOKEN", "x")
    monkeypatch.setenv("NVIDIA_API_KEY", "x")
    assert llm.chat({"provider": provider, "model": "any"}).openai_api_base == llm.OPENAI_COMPATIBLE[provider]


@pytest.mark.spec("M6")
def test_the_backup_answers_when_the_main_model_fails(monkeypatch):
    class Fake:
        def __init__(self, spec):
            self.name = spec["model"]

        def with_structured_output(self, schema, method):
            def reply(messages):
                if self.name == "main":
                    raise ValueError("rate limited")
                return self.name

            return RunnableLambda(reply)

    monkeypatch.setenv("HF_TOKEN", "x")
    monkeypatch.setattr(llm, "chat", Fake)
    settings = load_settings()
    settings.models = {"fast": MAIN | {"backup": BACKUP}}
    assert llm.ask(Context(settings), "fast", dict, "system", "user", stub=None) == "spare"
