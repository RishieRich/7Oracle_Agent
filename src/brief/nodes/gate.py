"""Code node: assemble the edition, then refuse it if any rule is broken."""

import re
from collections.abc import Container, Iterator
from datetime import date
from textwrap import shorten

from langgraph.runtime import Runtime

from brief.config import now
from brief.state import Context, RunState, ranked_items
from brief.tools.facts import has_link, is_iso_date, norm_url, unsupported_numbers

LABS = {
    "anthropic": "Anthropic",
    "claude": "Claude",
    "openai": "OpenAI",
    "google": "Google",
    "nvidia": "NVIDIA",
    "others": "Across the field",
}
HEALTH_STATES = {"ok", "partial", "quiet", "failed"}
REQUIRED = ("title", "url", "source", "lab", "date", "blurb", "why")


def preview(title: str, summary: str, limit: int = 200) -> str:
    """The start of a summary: without the title some feeds repeat, and whole sentences when they fit."""
    text = re.sub(rf"^{re.escape(title)}\s+(?=[A-Z])", "", " ".join(summary.split()))
    if len(text) <= limit:
        return text
    whole = re.match(r".*[.!?](?=\s)", text[: limit + 1])
    return whole[0] if whole else shorten(text, limit, placeholder=" …")


def covers(dates: list[str]) -> str:
    if not dates:
        return ""
    first, last = date.fromisoformat(min(dates)), date.fromisoformat(max(dates))
    if first == last:
        return f"{last.day} {last:%b}"
    if first.month == last.month:
        return f"{first.day}–{last.day} {last:%b}"
    return f"{first.day} {first:%b} – {last.day} {last:%b}"


def assemble(state: RunState) -> dict:
    """Everything factual on the page is built here, by code, from collected posts."""
    posts = {c["id"]: c for c in state["candidates"]}
    picks, editorial = state["picks"], state.get("editorial") or {}
    stamp = now()
    updated = stamp.strftime("%d %b %Y, %H:%M IST")

    def link(post):
        return {key: post[key] for key in ("title", "url", "date")}

    def also(item):
        return [link(posts[i]) | {"source": posts[i]["source"]} for i in picks["also_ids"][item["id"]]]

    must = [item | {"also": also(item)} for item in ranked_items(state)]

    radar = []
    for lab, name in LABS.items():
        items = [link(posts[i]) for i in picks["radar_ids"] if posts[i]["group"] == lab]
        if items:
            radar.append({"lab": lab, "name": name, "items": items})

    learn = []
    for post in (posts[i] for i in picks["learn_ids"]):
        initials = "".join(word[0] for word in post["source"].split("(")[0].split()[:2]).upper()
        blurb = preview(post["title"], post["summary"])
        learn.append(link(post) | {"who": post["source"], "initials": initials, "blurb": blurb})

    action, index = {}, editorial.get("must_index", -1)
    if 0 <= index < len(must):
        url = must[index]["url"]
        action = {"title": editorial["action_title"], "text": editorial["action_text"], "url": url}

    return {
        "date": stamp.date().isoformat(),
        "updated": updated,
        "summary": editorial.get("summary", ""),
        "thought": editorial.get("thought", ""),
        "covers": covers([m["date"] for m in must]),
        "must": must,
        "action": action,
        "radar": radar,
        "learn": learn,
        "health": {"run_at": updated, "window_days": state["window_days"], "sources": state["health"]},
    }


def problems(draft: dict, known_urls: set[str], site_urls: set[str], recent: Container[str]) -> list[str]:
    """Every reason not to publish. An empty list opens the gate."""
    must, radar = draft.get("must", []), draft.get("radar", [])
    groups = [must, *(m.get("also", []) for m in must), *(g["items"] for g in radar), draft.get("learn", [])]
    links = [entry for group in groups for entry in group]
    return [
        *must_problems(must, recent),
        *(problem for entry in links for problem in link_problems(entry, known_urls, site_urls)),
        *label_problems(radar, draft.get("health", {}).get("sources", [])),
        *editor_problems(draft, must),
        *(f"link in the text: {text}" for text in written(draft) if has_link(text)),
    ]


def written(draft: dict) -> list[str]:
    """All text an agent wrote. Links belong in link fields, which only code fills."""
    action = draft.get("action", {})
    texts = [draft.get("summary"), draft.get("thought"), action.get("title"), action.get("text")]
    texts += [item.get(key) for item in draft.get("must", []) for key in ("blurb", "why")]
    return [text for text in texts if text]


def must_problems(must: list[dict], recent: Container[str]) -> Iterator[str]:
    if not 1 <= len(must) <= 5:
        yield f"must has {len(must)} items, needs 1 to 5"
    for item in must:
        yield from (f"must item is missing {key}" for key in REQUIRED if not item.get(key))
        if not (item.get("checked") or item.get("thin")):
            yield f"unchecked must item: {item.get('title')}"
        if norm_url(item.get("url", "")) in recent:
            yield f"repeats a recent pick: {item['url']}"


def link_problems(entry: dict, known_urls: set[str], site_urls: set[str]) -> Iterator[str]:
    url, day = entry.get("url", ""), entry.get("date", "")
    if not url.startswith("https://"):
        yield f"not an https link: {url}"
    if norm_url(url) in site_urls:
        yield f"index page, not a post: {url}"
    elif url not in known_urls:
        yield f"link was not collected from any feed: {url}"
    if not is_iso_date(day):
        yield f"date is not YYYY-MM-DD: {day}"


def label_problems(radar: list[dict], sources: list[dict]) -> Iterator[str]:
    yield from (f"unknown lab: {g.get('lab')}" for g in radar if g.get("lab") not in LABS)
    yield from (
        f"unknown health state: {s.get('status')}" for s in sources if s.get("status") not in HEALTH_STATES
    )


def editor_problems(draft: dict, must: list[dict]) -> Iterator[str]:
    if draft.get("action", {}).get("url") not in {m.get("url") for m in must}:
        yield "action does not point at a must-read"
    basis = " ".join(f"{m.get('title')} {m.get('blurb')}" for m in must)
    if extra := unsupported_numbers(draft.get("summary", ""), basis):
        yield f"summary has numbers that no must-read has: {', '.join(extra)}"


def node(state: RunState, runtime: Runtime[Context]):
    settings = runtime.context.settings
    draft = assemble(state)
    failures = problems(
        draft,
        known_urls={c["url"] for c in state["candidates"]},
        site_urls={norm_url(s["site"]) for s in settings.sources},
        recent=state["covered"],
    )
    return {"draft": draft, "failures": failures}


def route(state: RunState) -> str:
    return "keep_previous" if state["failures"] else "publish"
