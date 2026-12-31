"""Spec 009: behind the scenes."""

import json
from typing import get_args

import pytest
from langchain_core.language_models import GenericFakeChatModel
from langchain_core.messages import AIMessage
from langchain_core.runnables import RunnableLambda
from langgraph.graph import START, StateGraph

from brief.agents.check import agent as check
from brief.agents.edit import agent as edit
from brief.agents.write import agent as write
from brief.config import ROOT
from brief.tracing import Usage

FORGED = "It is 999 times faster than PLANTED-WORDS."


def saved(settings) -> dict:
    """The newest edition as it was stored."""
    return json.loads(max(settings.data_dir.glob("????-??-??.json")).read_text(encoding="utf-8"))


@pytest.fixture
def one_bad_draft(script):
    """A writer and an editor whose first drafts invent a number."""

    def careless(field):
        def reply(prompt, usual):
            return usual if "failed the fact check" in prompt else usual.model_copy(update={field: FORGED})

        return reply

    script(write, careless("blurb"))
    script(edit, careless("summary"))


@pytest.mark.spec("P1")
def test_every_check_is_recorded_in_order(offline, one_bad_draft):
    settings, run = offline
    run("one")
    edition = saved(settings)
    assert [item["checks"] for item in edition["must"]] == [[["number"], []]] * 5
    assert edition["trail"]["checks"] == [["number"], []]


@pytest.mark.spec("P2")
def test_a_story_that_never_passed_ends_with_its_fault(offline, script):
    bad = check.Claim(sentence="x", supported=False, fault="stretched", reason="too strong")
    script(check, lambda prompt, usual: check.Verdict(claims=[bad]))
    settings, run = offline
    run("one")
    for item in saved(settings)["must"]:
        assert item["checks"] == [["stretched"]] * 3 and not item["checked"]
    assert "source’s own words" in template()


@pytest.mark.spec("P3")
def test_the_steps_before_the_fan_out_are_counted(offline, run_on):
    first = run_on(1)
    second = run_on(0)
    path = saved(offline[0])["trail"]
    assert path["recalled"] == len(first["draft"]["must"]) + sum(
        len(m["also"]) for m in first["draft"]["must"]
    )
    assert path["posts"] == len(second["candidates"]) >= path["ranked"] > 0
    assert path["new"] == sum(post["fresh"] for post in second["candidates"])


@pytest.mark.spec("P4")
def test_an_agent_is_shown_with_the_models_that_answered():
    def answer(model):
        used = {"input_tokens": 1, "output_tokens": 1, "total_tokens": 2}
        reply = AIMessage("{}", usage_metadata=used, response_metadata={"model_name": model})
        return GenericFakeChatModel(messages=iter([reply]))

    def step(*models):  # a node that calls these models. The text of the state does not matter
        return lambda state: {"said": [model.invoke("hi").content for model in models][-1]}

    busy = RunnableLambda(lambda text: 1 / 0)
    graph = StateGraph(dict)
    graph.add_node("write", step(answer("main"), busy.with_fallbacks([answer("backup")])))
    graph.add_node("edit", step(answer("main")))
    graph.add_edge(START, "write")
    graph.add_edge("write", "edit")
    usage = Usage()
    graph.compile().invoke({}, {"callbacks": [usage]})
    assert usage.models() == {"write": ["backup", "main"], "edit": ["main"]}
    assert usage.usage_metadata["main"]["total_tokens"] == 4


@pytest.mark.spec("P5")
def test_no_rejected_words_reach_the_page(offline, script, one_bad_draft):
    settings, run = offline
    run("one")
    files = [*settings.docs_dir.glob("*.html"), *settings.data_dir.glob("*.json")]
    assert len(files) == 4
    for file in files:
        assert "PLANTED-WORDS" not in file.read_text(encoding="utf-8")


def template() -> str:
    return (ROOT / "web" / "template.html").read_text(encoding="utf-8")


@pytest.mark.spec("P6")
def test_every_kind_of_fault_has_plain_words():
    kinds = set(get_args(check.Claim.model_fields["fault"].annotation)) - {"none"} | {"number"}
    words = template().split("var FAULTS = {")[1].split("};")[0]
    assert {line.split(":")[0].strip() for line in words.strip().splitlines()} == kinds


@pytest.mark.spec("P7")
def test_a_past_page_has_its_own_path(offline, run_on):
    past, _ = run_on(1), run_on(0)
    page = (offline[0].docs_dir / f"{past['draft']['date']}.html").read_text(encoding="utf-8")
    assert '"trail": {' in page
    assert 'id="tab-how" aria-controls="view-how" data-view="how" hidden' in page  # shown only with a trail
