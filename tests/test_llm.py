"""Choosing models: which keys are needed, and when a backup takes over. No network."""

import pytest
from langchain_core.runnables import RunnableLambda

from brief import llm
from brief.config import load_settings
from brief.state import Context

MAIN = {"provider": "groq", "model": "main"}
BACKUP = {"provider": "cloudflare", "model": "spare"}


def add_backup_keys(monkeypatch):
    monkeypatch.setenv("CLOUDFLARE_API_TOKEN", "x")
    monkeypatch.setenv("CLOUDFLARE_ACCOUNT_ID", "my-account")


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
    monkeypatch.setenv("CLOUDFLARE_API_TOKEN", "x")
    assert llm.usable(spec) == [spec]  # it needs the account ID as well
    add_backup_keys(monkeypatch)
    assert llm.usable(spec) == [spec, BACKUP]


@pytest.mark.parametrize("provider", llm.OPENAI_COMPATIBLE)
def test_compatible_providers_get_their_own_address(provider, monkeypatch):
    add_backup_keys(monkeypatch)
    for key in ("NVIDIA_API_KEY", "GEMINI_API_KEY"):
        monkeypatch.setenv(key, "x")
    expected = llm.OPENAI_COMPATIBLE[provider].replace("{CLOUDFLARE_ACCOUNT_ID}", "my-account")
    assert llm.chat({"provider": provider, "model": "any"}, 1).openai_api_base == expected


@pytest.mark.spec("M6")
def test_the_backup_answers_when_the_main_model_fails(monkeypatch):
    calls, tries = [], {}

    class Fake:
        def __init__(self, spec, retries):
            self.name = spec["model"]
            tries[self.name] = retries

        def with_structured_output(self, schema, method):
            def reply(messages):
                calls.append(self.name)
                if self.name == "main":
                    raise ConnectionError("overloaded")
                return self.name

            return RunnableLambda(reply)

    add_backup_keys(monkeypatch)
    monkeypatch.setattr(llm, "chat", Fake)
    settings = load_settings()
    settings.models = {"fast": MAIN | {"backup": BACKUP}}
    assert llm.ask(Context(settings), "fast", dict, "system", "user", stub=None) == "spare"
    assert calls == ["main", "spare"] and tries["main"] < tries["spare"]  # quick to give up, then patient


@pytest.mark.spec("M6")
def test_a_model_with_a_backup_gets_less_time(monkeypatch):
    monkeypatch.setenv("NVIDIA_API_KEY", "x")
    first, last = (llm.chat({"provider": "nvidia", "model": "any"}, retries) for retries in (0, 5))
    assert first.request_timeout < last.request_timeout
