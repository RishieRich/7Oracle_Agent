"""The whole graph, offline: publish, memory, retry loop, fail-closed gate and resume."""

import json

import pytest

from brief.agents.check import agent as check
from brief.agents.edit import agent as edit
from brief.agents.write import agent as write
from brief.offline import offline_setup
from brief.runner import run_brief


@pytest.fixture
def offline(tmp_path, monkeypatch):
    for key in ("LANGFUSE_PUBLIC_KEY", "LANGFUSE_SECRET_KEY", "LANGSMITH_TRACING", "GITHUB_REPOSITORY"):
        monkeypatch.delenv(key, raising=False)
    settings, context = offline_setup(tmp_path)

    def run(run_id, **options):
        return run_brief(settings, run_id, **options, **context)

    return settings, run


def links(state):
    return {item["url"] for item in state["draft"]["must"]}


def page(settings):
    return (settings.docs_dir / "index.html").read_text(encoding="utf-8")


@pytest.mark.spec("B1")
def test_a_run_publishes_a_page(offline):
    settings, run = offline
    state = run("one")
    draft = state["draft"]
    assert state["failures"] == []
    assert len(draft["must"]) == 5 and draft["action"]["url"] in links(state)
    assert "__BRIEF" not in page(settings) and draft["must"][0]["title"] in page(settings)
    health = {h["id"]: h["status"] for h in state["health"]}
    assert health["sample-anthropic"] == "partial"
    assert health["sample-nvidia"] == "quiet"
    assert health["sample-broken"] == "failed"


@pytest.mark.spec("B2")
def test_a_second_run_repeats_no_must_read(offline):
    _, run = offline
    assert not links(run("one")) & links(run("two"))


@pytest.mark.spec("B3")
def test_a_bad_blurb_is_rewritten_twice_then_replaced(offline, monkeypatch):
    prompts = []

    def invent(context, role, schema, system, user, stub):
        prompts.append(user)
        return write.Draft(blurb="It is 999 times faster.", why="Worth a look.")

    monkeypatch.setattr(write, "ask", invent)
    items = offline[1]("one")["draft"]["must"]
    assert len(prompts) == 3 * len(items)  # first draft plus two rewrites each
    assert any("999 is not in the source" in prompt for prompt in prompts)
    for item in items:
        assert not item["checked"] and item["thin"] and item["rewrites"] == 2
        assert "999" not in item["blurb"]


@pytest.mark.spec("B4")
def test_an_unsupported_why_is_never_published(offline, monkeypatch):
    def reject_advice(context, role, schema, system, user, stub):
        bad = check.Claim(sentence="It is certified.", supported=False, reason="not in SOURCE")
        return check.Verdict(claims=[bad]) if "It is certified." in user else stub()

    def overclaim(context, role, schema, system, user, stub):
        return stub().model_copy(update={"why": "It is certified."})

    monkeypatch.setattr(check, "ask", reject_advice)
    monkeypatch.setattr(write, "ask", overclaim)
    state = offline[1]("one")
    assert state["failures"] == []
    assert all("certified" not in item["why"] and not item["checked"] for item in state["draft"]["must"])


@pytest.mark.spec("B5")
def test_bad_editor_text_is_rewritten_twice_then_replaced(offline, monkeypatch):
    prompts = []

    def invent(context, role, schema, system, user, stub):
        prompts.append(user)
        return stub().model_copy(update={"action_text": "Save 999 hours."})

    monkeypatch.setattr(edit, "ask", invent)
    state = offline[1]("one")
    assert len(prompts) == 3 and "999 is not in the source" in prompts[-1]
    assert state["failures"] == [] and "999" not in state["draft"]["action"]["text"]


@pytest.mark.spec("B6")
def test_a_failed_gate_keeps_the_previous_page(offline, monkeypatch):
    settings, run = offline
    first = run("one")

    def off_the_list(context, role, schema, system, user, stub):
        return stub().model_copy(update={"must_index": 9})

    monkeypatch.setattr(edit, "ask", off_the_list)
    second = run("two")
    assert second["failures"] == ["action does not point at a must-read"]
    assert first["draft"]["must"][0]["title"] in page(settings)
    runs = json.loads((settings.data_dir / "runs.json").read_text(encoding="utf-8"))
    assert [r["status"] for r in runs] == ["kept previous", "published"]


@pytest.mark.spec("B7")
def test_a_stopped_run_resumes_without_rewriting(offline, monkeypatch):
    _, run = offline

    def out_of_quota(*args, **kwargs):
        raise RuntimeError("quota")

    with monkeypatch.context() as patch:
        patch.setattr(edit, "ask", out_of_quota)
        with pytest.raises(RuntimeError):
            run("one")

    monkeypatch.setattr(write, "ask", out_of_quota)  # the writers must not run again
    assert run("one", resume=True)["failures"] == []
