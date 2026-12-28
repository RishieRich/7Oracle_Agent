"""Spec 004: past editions."""

import json
import re

import pytest

from brief.agents.edit import agent as edit


@pytest.fixture
def edition(offline, run_on):
    """Run the edition of some days ago. Returns its date and the docs folder."""

    def go(days_ago):
        return run_on(days_ago)["draft"]["date"], offline[0].docs_dir

    return go


def data(path) -> dict:
    """The edition a page was built from."""
    return json.loads(re.search(r'id="brief-data">(.*?)</script>', path.read_text(encoding="utf-8"), re.S)[1])


@pytest.mark.spec("A1")
def test_an_edition_gets_its_own_page(edition):
    day, docs = edition(0)
    assert data(docs / f"{day}.html")["must"] == data(docs / "index.html")["must"]


@pytest.mark.spec("A2")
def test_the_latest_page_lists_earlier_editions(edition):
    first, _ = edition(2)
    second, docs = edition(1)
    latest, _ = edition(0)
    page = data(docs / "index.html")
    assert page["date"] == latest
    assert [past["date"] for past in page["editions"]] == [second, first]
    assert page["editions"][0]["title"] == data(docs / f"{second}.html")["must"][0]["title"]


@pytest.mark.spec("A3")
def test_later_runs_leave_past_pages_alone(edition, script):
    first, docs = edition(2)
    second, _ = edition(1)
    before = {day: (docs / f"{day}.html").read_bytes() for day in (first, second)}

    script(edit, lambda user, usual: usual.model_copy(update={"must_index": 9}))
    rejected, _ = edition(0)
    assert not (docs / f"{rejected}.html").exists()
    assert before == {day: (docs / f"{day}.html").read_bytes() for day in before}
    page = data(docs / "index.html")
    assert page["date"] == second and [past["date"] for past in page["editions"]] == [first]


@pytest.mark.spec("A4")
def test_a_past_page_holds_only_its_own_edition(edition):
    edition(1)
    day, docs = edition(0)
    past = data(docs / f"{day}.html")
    assert past["archived"] and not {"runs", "editions", "candidates"} & past.keys()


@pytest.mark.spec("A5")
def test_an_edition_without_a_page_is_not_listed(edition):
    first, docs = edition(1)
    (docs / f"{first}.html").unlink()
    edition(0)
    assert data(docs / "index.html")["editions"] == []
