"""Spec 004: past editions."""

import json
import re
from datetime import timedelta

import pytest

from brief.agents.edit import agent as edit
from brief.config import now
from brief.nodes import gate


@pytest.fixture
def run_on(offline, monkeypatch):
    """Run an edition dated some days ago. Returns its date and the docs folder."""
    settings, run = offline

    def go(days_ago):
        stamp = now() - timedelta(days=days_ago)
        monkeypatch.setattr(gate, "now", lambda: stamp)
        run(f"{days_ago} days ago")
        return stamp.date().isoformat(), settings.docs_dir

    return go


def data(path) -> dict:
    """The edition a page was built from."""
    return json.loads(re.search(r'id="brief-data">(.*?)</script>', path.read_text(encoding="utf-8"), re.S)[1])


@pytest.mark.spec("A1")
def test_an_edition_gets_its_own_page(run_on):
    day, docs = run_on(0)
    assert data(docs / f"{day}.html")["must"] == data(docs / "index.html")["must"]


@pytest.mark.spec("A2")
def test_the_latest_page_lists_earlier_editions(run_on):
    first, _ = run_on(2)
    second, docs = run_on(1)
    latest, _ = run_on(0)
    page = data(docs / "index.html")
    assert page["date"] == latest
    assert [edition["date"] for edition in page["editions"]] == [second, first]
    assert page["editions"][0]["title"] == data(docs / f"{second}.html")["must"][0]["title"]


@pytest.mark.spec("A3")
def test_later_runs_leave_past_pages_alone(run_on, script):
    first, docs = run_on(2)
    second, _ = run_on(1)
    before = {day: (docs / f"{day}.html").read_bytes() for day in (first, second)}

    script(edit, lambda user, usual: usual.model_copy(update={"must_index": 9}))
    rejected, _ = run_on(0)
    assert not (docs / f"{rejected}.html").exists()
    assert before == {day: (docs / f"{day}.html").read_bytes() for day in before}
    page = data(docs / "index.html")
    assert page["date"] == second and [edition["date"] for edition in page["editions"]] == [first]


@pytest.mark.spec("A4")
def test_a_past_page_holds_only_its_own_edition(run_on):
    run_on(1)
    day, docs = run_on(0)
    past = data(docs / f"{day}.html")
    assert past["archived"] and not {"runs", "editions", "candidates"} & past.keys()


@pytest.mark.spec("A5")
def test_an_edition_without_a_page_is_not_listed(run_on):
    first, docs = run_on(1)
    (docs / f"{first}.html").unlink()
    run_on(0)
    assert data(docs / "index.html")["editions"] == []
