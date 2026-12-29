"""Read RSS and Atom feeds. Code owns every fact here: links, dates, names and health."""

import html
import re
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta

import feedparser
import httpx

from brief.config import IST
from brief.tools.facts import LINK, norm_url, visible
from brief.tools.web import download


def get(url: str) -> tuple[list, str | None, float]:
    """Fetch one feed as (entries, error, seconds). Network trouble is reported, not raised."""
    start = time.time()
    try:
        # sanitising is slow and redundant: clean() strips tags and the page inserts plain text
        feed = feedparser.parse(download(url), sanitize_html=False, resolve_relative_uris=False)
        error = "not a valid feed" if feed.bozo and not feed.entries else None
        return feed.entries, error, time.time() - start
    except httpx.HTTPStatusError as e:
        return [], f"HTTP {e.response.status_code}", time.time() - start
    except (httpx.HTTPError, httpx.InvalidURL) as e:
        return [], type(e).__name__, time.time() - start


def clean(text: str, limit: int = 300) -> str:
    """Feed text without markup, links or hidden characters, clipped."""
    text = visible(html.unescape(re.sub(r"<[^>]+>", " ", text or "")))
    return " ".join(LINK.sub(" ", text).split())[:limit]


def _published(entry) -> datetime | None:
    stamp = entry.get("published_parsed") or entry.get("updated_parsed")
    # built from the fields: converting a timestamp fails on Windows for dates before 1970
    return datetime(*stamp[:6], tzinfo=UTC) if stamp else None


def _dated(entries: list, now: datetime) -> list[tuple[datetime, str, str, str]]:
    """Usable entries as (when, title, link, summary). Undated, untitled and future ones are dropped,
    and so is a link that is not a web address: the gate would refuse the whole edition over it."""
    found = []
    for entry in entries:
        when, title, link = _published(entry), clean(entry.get("title", "")), entry.get("link", "")
        is_web = link.startswith(("https://", "http://"))
        if when and title and is_web and when <= now + timedelta(days=1):
            found.append((when, title, link, clean(entry.get("summary", ""))))
    return found


def _new_posts(source: dict, dated: list, now: datetime, window: int, rules: dict, seen: set) -> list[tuple]:
    """Posts inside the window that no earlier source had, as (when, post)."""
    # whole calendar days: many feeds give only a date, stamped at midnight
    keep_days = rules["people_window_days"] if source["group"] == "people" else window
    today, posts = now.astimezone(IST).date(), []
    for when, title, link, summary in dated:
        key, day = norm_url(link), when.astimezone(IST).date()
        age = (today - day).days
        if age > keep_days or key in seen or key == norm_url(source["site"]):
            continue
        seen.add(key)
        post = {
            "source_id": source["id"],
            "digest": source.get("digest", False),  # a list of other sites' headlines
            "source": source["name"],
            "group": source["group"],
            "title": title,
            "url": link.replace("http://", "https://", 1),
            "date": day.isoformat(),
            "summary": summary,
            "fresh": age <= window,
        }
        posts.append((when, post))
    return posts


def _status(source: dict, errors: list[str], age: int | None) -> tuple[str, str]:
    """(health state, detail). `age` is days since the newest post."""
    total = len(source["feeds"])
    if len(errors) == total:
        return "failed", "; ".join(sorted(set(errors)))
    if age is None:
        return "quiet", "no dated posts"
    if age > source["stale_days"]:
        return "quiet", f"no posts in {age} days"
    if errors:
        return "partial", f"{total - len(errors)} of {total} mirrors answered"
    return "ok", ""


def _read_source(source: dict, fetched: dict, now: datetime, window: int, rules: dict, seen: set):
    """One source -> (new posts, health record)."""
    answers = [fetched[url] for url in source["feeds"]]
    entries = [entry for got, error, _ in answers if not error for entry in got]
    errors = [error for _, error, _ in answers if error]
    dated = _dated(entries, now)
    posts = _new_posts(source, dated, now, window, rules, seen)
    latest = max((when for when, *_ in dated), default=None)
    status, detail = _status(source, errors, (now - latest).days if latest else None)
    health = {
        "id": source["id"],
        "status": status,
        "detail": detail,
        "mirrors_ok": len(answers) - len(errors),
        "mirrors_total": len(answers),
        "latest": latest.astimezone(IST).date().isoformat() if latest else None,
        "new": sum(post["fresh"] for _, post in posts),
        "entries": len(entries),
        "complete_pct": round(100 * len(dated) / len(entries)) if entries else 0,
        "seconds": round(max(seconds for *_, seconds in answers), 1),
    }
    posts.sort(key=lambda pair: pair[0], reverse=True)
    return posts[: rules["per_source"]], health


def collect(sources, rules, fetch=get, now=None) -> tuple[list[dict], list[dict], int]:
    """All feeds -> (candidate posts newest first, health per source, window in days)."""
    now = now or datetime.now(UTC)
    window = rules["window_days"]
    if now.astimezone(IST).weekday() == 0:
        window = max(window, 4)  # Monday covers the weekend
    urls = [url for source in sources for url in source["feeds"]]
    with ThreadPoolExecutor(10) as pool:
        fetched = dict(zip(urls, pool.map(fetch, urls), strict=True))

    seen, posts, health = set(), [], []
    for source in sources:
        found, record = _read_source(source, fetched, now, window, rules, seen)
        posts += found
        health.append(record)
    posts.sort(key=lambda pair: pair[0], reverse=True)
    return [{"id": f"c{i:03}", **post} for i, (_, post) in enumerate(posts, 1)], health, window
