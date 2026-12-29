"""Spec 003: one story, one place."""

from datetime import date, timedelta

import pytest

from brief.agents.rank import agent as rank
from brief.agents.write import agent as write
from brief.memory import recent_picks
from brief.tools.facts import norm_url
from evals import e1_gates


def post(id: str, group: str = "others", fresh: bool = True) -> dict:
    return {"id": id, "group": group, "fresh": fresh}


def ranking(*must, radar=(), learn=()) -> rank.Ranking:
    picks = [rank.Pick(id=main, event="", same_story=list(same)) for main, same in must]
    return rank.Ranking(must=picks, radar_ids=list(radar), learn_ids=list(learn))


@pytest.fixture
def grouped(offline, script):
    """Offline runs where the ranker puts the two newest posts in one story."""

    def group_top_two(user, usual):
        first, second, *rest = usual.must
        return usual.model_copy(
            update={"must": [rank.Pick(id=first.id, event="", same_story=[second.id]), *rest]}
        )

    script(rank, group_top_two)
    return offline


@pytest.mark.spec("S1")
def test_a_grouped_story_takes_one_place(grouped):
    must = grouped[1]("one")["draft"]["must"]
    assert len(must) == 4
    assert [len(item["also"]) for item in must] == [1, 0, 0, 0]
    assert must[0]["also"][0]["url"] not in {item["url"] for item in must}


@pytest.mark.spec("S2")
def test_code_drops_same_story_ids_the_ranker_may_not_use():
    pool = [post("a"), post("b"), post("c"), post("old", fresh=False)]
    picks = rank.sanitize(ranking(("a", ["b", "a", "old", "made-up"]), ("b", []), ("c", ["b"])), pool)
    assert picks["must_ids"] == ["a", "c"]
    assert picks["also_ids"] == {"a": ["b"], "c": []}


@pytest.mark.spec("S3")
def test_a_grouped_post_appears_nowhere_else():
    pool = [post("a"), post("b"), post("essay", group="people")]
    picks = rank.sanitize(ranking(("a", ["b", "essay"]), radar=["b"], learn=["essay"]), pool)
    assert picks["radar_ids"] == [] and picks["learn_ids"] == []


def test_a_story_that_does_not_fit_keeps_its_posts_available():
    pool = [post(i) for i in "abcdefg"]
    sixth = [(i, []) for i in "abcde"] + [("f", ["g"])]
    assert rank.sanitize(ranking(*sixth, radar=["f", "g"]), pool)["radar_ids"] == ["f", "g"]


@pytest.mark.spec("S4")
def test_no_link_of_a_covered_story_is_offered_again(grouped):
    settings, run = grouped
    state = run("one")
    story = state["draft"]["must"][0]
    links = {norm_url(entry["url"]) for entry in [story, *story["also"]]}
    published = date.fromisoformat(state["draft"]["date"])

    recent = recent_picks(settings.memory_db, published + timedelta(days=1), 7)
    offered = rank.eligible(state["candidates"], recent, settings.pipeline)
    assert links <= recent.keys()
    assert not links & {norm_url(c["url"]) for c in offered}
    assert not links & recent_picks(settings.memory_db, published + timedelta(days=7), 7).keys()


@pytest.mark.spec("S5")
def test_the_ranker_is_shown_what_was_covered(run_on, script):
    prompts = []
    script(rank, lambda user, usual: prompts.append(user) or usual)
    title = run_on(1)["draft"]["must"][0]["title"]
    run_on(0)
    assert title not in prompts[1].split("POSTS:")[1]
    assert title in prompts[1].split("ALREADY COVERED:")[1].split("POSTS:")[0]


@pytest.mark.spec("S6")
def test_the_gate_checks_also_covered_by_links():
    assert ("invented also link", True) in e1_gates.run()


@pytest.mark.spec("S7")
def test_the_writer_never_sees_a_grouped_post(grouped, script):
    prompts = []
    script(write, lambda user, usual: prompts.append(user) or usual)
    other = grouped[1]("one")["draft"]["must"][0]["also"][0]
    assert prompts and not any(other["title"] in prompt for prompt in prompts)


@pytest.mark.spec("S8")
def test_a_mark_in_front_of_an_id_does_not_lose_the_pick():
    pool = [post("c1"), post("c2"), post("c3")]
    picks = rank.sanitize(ranking(("4d14cd9b-c1", ["4d14cd9b_c2"]), radar=["4d14cd9b c3"]), pool)
    assert picks["also_ids"] == {"c1": ["c2"]} and picks["radar_ids"] == ["c3"]


@pytest.mark.spec("B14")
def test_a_quiet_day_still_gets_a_must_read():
    pool = [post("c1", "people", fresh=False), post("c2", "people"), post("c3")]
    picks = rank.sanitize(ranking(radar=["c3"], learn=["c1", "c2"]), pool)
    assert picks["must_ids"] == ["c2"]  # the first new one named, and it is not shown twice
    assert picks["learn_ids"] == ["c1"] and picks["radar_ids"] == ["c3"]
    assert rank.sanitize(ranking(learn=["c1"]), pool)["must_ids"] == []  # nothing new was named


@pytest.mark.spec("B15")
def test_a_digest_never_leads():
    pool = [post("c1") | {"digest": True}, post("c2", "people")]
    picks = rank.sanitize(ranking(("c1", []), radar=["c1"], learn=["c2"]), pool)
    assert picks["must_ids"] == ["c2"] and picks["radar_ids"] == ["c1"]
