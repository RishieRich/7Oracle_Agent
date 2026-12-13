"""Read RSS and Atom feeds. Code owns every fact here: links, dates, names and health."""

import html
import re
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta

import feedparser
import httpx

from brief.config import IST
from brief.tools.facts import norm_url

HEADERS = {"User-Agent": "frontier-brief/1.0"}


def get(url: str) -> tuple[list, str | None, float]:
    """Fetch one feed as (entries, error, seconds). Network trouble is reported, not raised."""
    start = time.time()
    try:
        response = httpx.get(url, timeout=25, follow_redirects=True, headers=HEADERS).raise_for_status()
        # sanitising is slow and redundant: clean() strips tags and the page inserts plain text
        feed = feedparser.parse(response.content, sanitize_html=False, resolve_relative_uris=False)
        error = "not a valid feed" if feed.bozo and not feed.entries else None
        return feed.entries, error, time.time() - start
    except httpx.HTTPStatusError as e:
        return [], f"HTTP {e.response.status_code}", time.time() - start
    except (httpx.HTTPError, httpx.InvalidURL) as e:
        return [], type(e).__name__, time.time() - start


def clean(text: str, limit: int = 300) -> str:
    """Feed text without markup, clipped."""
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", text or "")).split())[:limit]


def _published(entry) -> datetime | None:
    stamp = entry.get("published_parsed") or entry.get("updated_parsed")
    # built from the fields: converting a timestamp fails on Windows for dates before 1970
    return datetime(*stamp[:6], tzinfo=UTC) if stamp else None


def _read_source(source, fetched, now, window, rules, seen):
    """One source -> (new posts, health record)."""
    entries, errors, answered, slowest = [], [], 0, 0.0
    for url in source["feeds"]:
        got, error, seconds = fetched[url]
        slowest = max(slowest, seconds)
        if error:
            errors.append(error)
        else:
            answered += 1
            entries += got

    # whole calendar days: many feeds give only a date, stamped at midnight
    keep_days = rules["people_window_days"] if source["group"] == "people" else window
    today = now.astimezone(IST).date()
    posts, latest, complete = [], None, 0
    for entry in entries:
        when, link, title = _published(entry), entry.get("link", ""), clean(entry.get("title", ""))
        if not (when and link and title) or when > now + timedelta(days=1):
            continue
        complete += 1
        latest = max(latest or when, when)
        key, day = norm_url(link), when.astimezone(IST).date()
        if (today - day).days > keep_days or key in seen or key == norm_url(source["site"]):
            continue
        seen.add(key)
        posts.append((when, {
            "source_id": source["id"], "source": source["name"], "group": source["group"],
            "title": title, "url": link.replace("http://", "https://", 1),
            "date": day.isoformat(),
            "summary": clean(entry.get("summary", "")),
            "fresh": (today - day).days <= window,
        }))  # fmt: skip

    age = (now - latest).days if latest else None
    if not answered:
        status, detail = "failed", "; ".join(sorted(set(errors)))
    elif age is None or age > source["stale_days"]:
        status, detail = "quiet", "no dated posts" if age is None else f"no posts in {age} days"
    elif answered < len(source["feeds"]):
        status, detail = "partial", f"{answered} of {len(source['feeds'])} mirrors answered"
    else:
        status, detail = "ok", ""
    health = {
        "id": source["id"], "status": status, "detail": detail,
        "mirrors_ok": answered, "mirrors_total": len(source["feeds"]),
        "latest": latest.astimezone(IST).date().isoformat() if latest else None,
        "new": sum(post["fresh"] for _, post in posts),
        "entries": len(entries), "complete_pct": round(100 * complete / len(entries)) if entries else 0,
        "seconds": round(slowest, 1),
    }  # fmt: skip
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
