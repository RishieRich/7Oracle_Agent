"""Spec 002: every file in config/models/ is held to the same rules."""

import json
import re

import pytest

from brief import __main__ as cli
from brief.config import ROOT, load_settings, suites
from brief.llm import KEYS, OPENAI_COMPATIBLE
from brief.offline import offline_setup
from brief.runner import run_brief


def specs(models: dict, role: str) -> list[dict]:
    """A role's main model and its backup."""
    return [spec for spec in (models[role], models[role].get("backup")) if spec]


def family(spec: dict) -> str:
    """openai/gpt-oss-120b -> gpt"""
    return re.match(r"[a-z]+", spec["model"].split("/")[-1])[0]


@pytest.fixture(params=suites())
def models(request, monkeypatch):
    monkeypatch.setenv("BRIEF_MODELS", request.param)
    return load_settings().models


@pytest.mark.spec("M1")
def test_the_environment_picks_the_suite(monkeypatch):
    monkeypatch.setenv("BRIEF_MODELS", "local")
    assert load_settings().suite == "local"
    monkeypatch.setenv("BRIEF_MODELS", "")  # how GitHub passes a variable that is not set
    assert load_settings().suite == "free"


@pytest.mark.spec("M2")
def test_an_unknown_suite_lists_the_valid_ones(monkeypatch):
    monkeypatch.setenv("BRIEF_MODELS", "nope")
    with pytest.raises(SystemExit, match="free, gemini4, local, nvidia"):
        load_settings()


@pytest.mark.spec("M3")
def test_checker_is_a_different_model_family_from_writer(models):
    writers, checkers = ({family(spec) for spec in specs(models, role)} for role in ("writer", "checker"))
    assert not writers & checkers


@pytest.mark.spec("M4")
def test_every_role_has_a_model_from_a_known_provider(models):
    assert set(models) == {"fast", "writer", "checker"}
    providers = {spec["provider"] for role in models for spec in specs(models, role)}
    assert providers <= KEYS.keys() | OPENAI_COMPATIBLE.keys()


@pytest.mark.spec("M7")
def test_no_model_id_is_written_in_python(models):
    code = "".join(path.read_text(encoding="utf-8") for path in (ROOT / "src").rglob("*.py"))
    names = [spec["model"].split("/")[-1] for role in models for spec in specs(models, role)]
    assert [name for name in names if name in code] == []


@pytest.mark.spec("M8")
def test_the_run_log_names_the_suite(tmp_path, monkeypatch):
    monkeypatch.setenv("BRIEF_MODELS", "local")
    settings, context = offline_setup(tmp_path)
    run_brief(settings, "one", **context)
    assert json.loads((settings.data_dir / "runs.json").read_text(encoding="utf-8"))[0]["models"] == "local"


@pytest.mark.spec("M9")
def test_doctor_fails_a_model_without_structured_output(monkeypatch, capsys):
    class PlainTextOnly:
        def with_structured_output(self, schema, method):
            raise ValueError("no structured output")

        def invoke(self, messages):
            return "OK"

    monkeypatch.setattr("brief.llm.chat", lambda spec, retries: PlainTextOnly())
    with pytest.raises(SystemExit) as stop:
        cli.doctor(None)
    assert stop.value.code
    assert "no structured output" in capsys.readouterr().out
