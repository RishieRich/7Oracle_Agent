"""The deterministic core: numbers, links, page trimming, feed window and health."""

import os
import time
from datetime import UTC, datetime, timedelta

import pytest

from brief.config import load_env, load_settings
from brief.tools.facts import is_iso_date, norm_url, unsupported_numbers
from brief.tools.feeds import collect
from brief.tools.pages import trim

NOW = datetime(2026, 12, 9, 6, 0, tzinfo=UTC)  # a Wednesday


def entry(path: str, hours_ago: int) -> dict:
    stamp = time.gmtime((NOW - timedelta(hours=hours_ago)).timestamp())
    return {"title": path, "link": f"https://example.com/{path}", "published_parsed": stamp}


@pytest.mark.spec("B9")
def test_numbers_must_come_from_the_source():
    source = "Version 2.1 scores 71% on 1,000 tasks."
    assert unsupported_numbers("2.1 reached 71 percent on 1000 tasks", source) == []
    assert unsupported_numbers("2.2 reached 81%", source) == ["2.2", "81"]


def test_link_key_ignores_tracking_but_keeps_post_ids():
    assert norm_url("http://www.example.com/a/?utm_source=x#top") == "https://example.com/a"
    assert norm_url("https://example.com/?p=1") != norm_url("https://example.com/?p=2")
    assert is_iso_date("2026-12-09") and not is_iso_date("late Nov") and not is_iso_date("20261209")


def test_trim_keeps_the_opening_and_the_numbers():
    text = "\n".join(["Opening line.", "filler " * 40, "Costs fell 12% this year."])
    assert trim(text, 100) == "Opening line.\nCosts fell 12% this year."


@pytest.mark.spec("B10")
def test_collect_applies_window_dedupe_and_health():
    sources = [
        {"id": "lab", "name": "Lab", "group": "others", "site": "https://example.com/blog",
         "feeds": ["a", "b", "down"], "stale_days": 30},
    ]  # fmt: skip
    feeds = {"a": [entry("new", 3), entry("old", 100), entry("blog", 1)], "b": [entry("new", 3)]}

    def fetch(url):
        return (feeds[url], None, 0.1) if url in feeds else ([], "HTTP 500", 0.1)

    rules = load_settings().pipeline
    posts, health, window = collect(sources, rules, fetch=fetch, now=NOW)
    assert window == 2
    assert [p["title"] for p in posts] == ["new"]  # old post, duplicate and index page are dropped
    assert health[0]["status"] == "partial" and health[0]["mirrors_ok"] == 2

    monday = NOW - timedelta(days=2)
    assert collect(sources, rules, fetch=fetch, now=monday)[2] == 4


def test_a_feed_with_a_date_before_1970_does_not_crash():
    broken = {
        "title": "old",
        "link": "https://example.com/old",
        "published_parsed": time.struct_time((1969, 1, 1, 0, 0, 0, 2, 1, 0)),
    }
    source = {
        "id": "a",
        "name": "A",
        "group": "others",
        "site": "https://example.com",
        "feeds": ["a"],
        "stale_days": 30,
    }
    posts, health, _ = collect(
        [source], load_settings().pipeline, fetch=lambda url: ([broken], None, 0.1), now=NOW
    )
    assert posts == [] and health[0]["status"] == "quiet"


def test_a_date_only_post_from_two_days_ago_is_still_new():
    at_cron_time = datetime(2026, 12, 9, 0, 30, tzinfo=UTC)
    date_only = {
        "title": "essay",
        "link": "https://example.com/essay",
        "published_parsed": time.struct_time((2026, 12, 7, 0, 0, 0, 0, 341, 0)),
    }
    source = {"id": "a", "name": "A", "group": "others", "site": "https://example.com", "feeds": ["a"]}
    posts, _, _ = collect(
        [source | {"stale_days": 30}],
        load_settings().pipeline,
        fetch=lambda url: ([date_only], None, 0.1),
        now=at_cron_time,
    )
    assert posts[0]["fresh"]


def test_env_file_beats_a_stale_shell_variable(tmp_path, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "stale")
    monkeypatch.setenv("GROQ_API_KEY", "from-shell")
    (tmp_path / ".env").write_text("GEMINI_API_KEY=fresh\nGROQ_API_KEY=\n", encoding="utf-8")
    load_env(tmp_path / ".env")
    assert os.environ["GEMINI_API_KEY"] == "fresh" and os.environ["GROQ_API_KEY"] == "from-shell"
