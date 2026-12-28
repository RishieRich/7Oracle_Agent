"""Spec 005: the reader's ratings measure the ranker."""

import json

import pytest

from brief.config import ROOT
from brief.state import Context
from evals import run_evals

NEWEST_FIVE = ["c1", "c2", "c3", "c4", "c5"]


def url(id: str) -> str:
    return f"https://example.com/{id}"


@pytest.fixture
def rate(offline, monkeypatch, tmp_path):
    """Save `days` of ten posts with the given ratings, and have the ranker pick `picks`."""
    settings, _ = offline
    monkeypatch.setattr(run_evals, "RATINGS", tmp_path / "ratings")

    def go(picks, ratings, days=1):
        ids = [f"c{n}" for n in range(1, 11)]
        posts = [{"id": id, "url": url(id), "group": "others", "fresh": True} for id in ids]
        run_evals.RATINGS.mkdir()
        settings.data_dir.mkdir(parents=True, exist_ok=True)
        for day in range(1, days + 1):
            name = f"2026-12-{day:02}.json"
            (settings.data_dir / name).write_text(json.dumps({"candidates": posts}))
            (run_evals.RATINGS / name).write_text(json.dumps({url(id): ok for id, ok in ratings.items()}))
        monkeypatch.setattr(run_evals, "choose", lambda context, pool: {"must_ids": picks})
        return run_evals.e3(Context(settings))

    return go


@pytest.mark.spec("R1")
def test_only_rated_picks_are_scored(rate, capsys):
    rate(["c1", "c2", "c3", "c9"], {"c1": True, "c2": True, "c3": False, "c7": True})
    assert "67% of 3 rated picks" in capsys.readouterr().out


@pytest.mark.spec("R2")
@pytest.mark.parametrize("picks, passes", [(["c6", "c7", "c8", "c9"], True), (NEWEST_FIVE, False)])
def test_the_ranker_must_beat_newest_first(rate, capsys, picks, passes):
    useful = {"c1": True, "c2": True, "c3": True, "c4": True, "c5": False}
    better = {"c6": True, "c7": True, "c8": True, "c9": True}
    assert rate(picks, useful | better, days=5) is passes
    assert "newest-first 80%" in capsys.readouterr().out


@pytest.mark.spec("R3")
def test_a_few_ratings_do_not_judge_the_ranker(rate, capsys):
    assert rate(["c1"], {"c1": False}, days=19)
    assert "too few" in capsys.readouterr().out


@pytest.mark.spec("R4")
def test_without_ratings_e3_needs_no_keys(monkeypatch, capsys, tmp_path):
    monkeypatch.setattr(run_evals, "RATINGS", tmp_path)
    monkeypatch.setattr(run_evals, "missing_keys", lambda models: ["GROQ_API_KEY"])
    monkeypatch.setattr("sys.argv", ["run_evals", "e3"])
    with pytest.raises(SystemExit) as stopped:
        run_evals.main()
    assert stopped.value.code == 0
    assert "skipped" in capsys.readouterr().out


@pytest.mark.spec("R5")
def test_the_daily_run_never_reads_ratings():
    code = "".join(path.read_text(encoding="utf-8") for path in (ROOT / "src").rglob("*.py"))
    assert "ratings" not in code
