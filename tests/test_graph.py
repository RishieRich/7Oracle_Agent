"""The whole graph, offline: publish, memory, retry loop, fail-closed gate and resume."""

import json
from datetime import date, timedelta
from types import SimpleNamespace

import pytest

from brief.agents.check import agent as check
from brief.agents.edit import agent as edit
from brief.agents.write import agent as write
from brief.memory import recent_picks, remember
from brief.nodes.gate import preview
from brief.nodes.item import load
from brief.state import Context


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
def test_the_next_day_repeats_no_must_read(run_on):
    assert not links(run_on(1)) & links(run_on(0))


@pytest.mark.spec("B11")
def test_a_second_run_on_a_day_starts_afresh(offline, run_on):
    yesterday, morning = run_on(1), run_on(0, "morning")
    again = run_on(0, "again")
    assert links(again) == links(morning) and not links(again) & links(yesterday)


@pytest.mark.spec("B11")
def test_memory_forgets_an_edition_that_was_replaced(tmp_path):
    db, day = tmp_path / "memory.sqlite", date(2026, 12, 28)
    remember(db, {"https://example.com/a": "A"}, day)
    remember(db, {"https://example.com/b": "B"}, day)
    assert recent_picks(db, day, 7) == {}
    assert recent_picks(db, day + timedelta(days=1), 7) == {"https://example.com/b": "B"}


@pytest.mark.spec("B3")
def test_a_bad_blurb_is_rewritten_twice_then_replaced(offline, script):
    prompts = []

    def invent(user, usual):
        prompts.append(user)
        return write.Draft(blurb="It is 999 times faster.", why="Worth a look.")

    script(write, invent)
    items = offline[1]("one")["draft"]["must"]
    assert len(prompts) == 3 * len(items)  # first draft plus two rewrites each
    assert any("999 is not in the source" in prompt for prompt in prompts)
    for item in items:
        assert not item["checked"] and item["thin"] and item["rewrites"] == 2
        assert "999" not in item["blurb"]


@pytest.mark.spec("B4")
def test_an_unsupported_why_is_never_published(offline, script):
    claim = "It is certified."
    bad = check.Claim(sentence=claim, supported=False, fault="added", reason="not in SOURCE")
    script(write, lambda user, usual: usual.model_copy(update={"why": claim}))
    script(check, lambda user, usual: check.Verdict(claims=[bad]) if claim in user else usual)
    state = offline[1]("one")
    assert state["failures"] == []
    assert all("certified" not in item["why"] and not item["checked"] for item in state["draft"]["must"])


@pytest.mark.spec("B5")
def test_bad_editor_text_is_rewritten_twice_then_replaced(offline, script):
    prompts = []

    def invent(user, usual):
        prompts.append(user)
        return usual.model_copy(update={"action_text": "Save 999 hours."})

    script(edit, invent)
    state = offline[1]("one")
    assert len(prompts) == 3 and "999 is not in the source" in prompts[-1]
    assert state["failures"] == [] and "999" not in state["draft"]["action"]["text"]


@pytest.mark.spec("B6")
def test_a_failed_gate_keeps_the_previous_page(offline, script):
    settings, run = offline
    first = run("one")

    script(edit, lambda user, usual: usual.model_copy(update={"must_index": 9}))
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


@pytest.mark.spec("B12")
def test_the_checker_accepts_the_date_and_source_the_writer_was_given(offline, monkeypatch):
    seen = {}

    def spy(name, change):
        def ask(context, role, schema, system, user, stub):
            seen.setdefault(name, user)
            return change(stub())

        return ask

    day = "5 December 2026"
    monkeypatch.setattr(
        write, "ask", spy("write", lambda d: d.model_copy(update={"blurb": f"Out on {day}."}))
    )
    monkeypatch.setattr(check, "ask", spy("check", lambda verdict: verdict))
    post = {"title": "T", "summary": "", "source": "Sample Lab", "date": "2026-12-05", "url": "x"}
    context = Context(offline[0], offline=True, fetch_page=lambda url, limit: None)
    runtime = SimpleNamespace(context=context)
    state = {"candidate": post, "lessons": []}
    state |= load(state, runtime)
    state |= write.node(state, runtime)
    assert check.node(state, runtime)["feedback"] == []
    assert all(f"Sample Lab, {day}" in seen[name] for name in ("write", "check"))


@pytest.mark.spec("B13")
def test_a_preview_drops_the_title_and_ends_with_a_sentence():
    summary = (
        "Endings A review of agentic engineering in 2.0 terms. There is a lot to think about " + "x " * 99
    )
    assert preview("Endings", summary) == "A review of agentic engineering in 2.0 terms."
    assert preview("Endings", "Endings are hard. " + "word " * 60) == "Endings are hard."
    assert preview("T", "no sentence ends here " * 20).endswith("…")
    assert preview("T", "A short summary") == "A short summary"
