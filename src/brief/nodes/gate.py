"""Code node: assemble the edition, then refuse it if any rule is broken."""

from datetime import date
from textwrap import shorten

from langgraph.runtime import Runtime

from brief.config import now
from brief.memory import recent_picks
from brief.state import Context, RunState, ranked_items
from brief.tools.facts import is_iso_date, norm_url, unsupported_numbers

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
    must, stamp = ranked_items(state), now()
    updated = stamp.strftime("%d %b %Y, %H:%M IST")

    def link(post):
        return {key: post[key] for key in ("title", "url", "date")}

    radar = []
    for lab, name in LABS.items():
        items = [link(posts[i]) for i in picks["radar_ids"] if posts[i]["group"] == lab]
        if items:
            radar.append({"lab": lab, "name": name, "items": items})

    learn = []
    for post in (posts[i] for i in picks["learn_ids"]):
        initials = "".join(word[0] for word in post["source"].split("(")[0].split()[:2]).upper()
        blurb = shorten(post["summary"], 160, placeholder=" …")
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


def problems(draft: dict, known_urls: set[str], site_urls: set[str], recent: set[str]) -> list[str]:
    """Every reason not to publish. An empty list opens the gate."""
    found = []
    must = draft.get("must", [])
    if not 1 <= len(must) <= 5:
        found.append(f"must has {len(must)} items, needs 1 to 5")
    for item in must:
        found += [f"must item is missing {key}" for key in REQUIRED if not item.get(key)]
        if not (item.get("checked") or item.get("thin")):
            found.append(f"unchecked must item: {item.get('title')}")
        if norm_url(item.get("url", "")) in recent:
            found.append(f"repeats a recent pick: {item['url']}")

    radar = [entry for group in draft.get("radar", []) for entry in group["items"]]
    for entry in must + radar + draft.get("learn", []):
        url, day = entry.get("url", ""), entry.get("date", "")
        if not url.startswith("https://"):
            found.append(f"not an https link: {url}")
        if norm_url(url) in site_urls:
            found.append(f"index page, not a post: {url}")
        elif url not in known_urls:
            found.append(f"link was not collected from any feed: {url}")
        if not is_iso_date(day):
            found.append(f"date is not YYYY-MM-DD: {day}")

    found += [f"unknown lab: {g.get('lab')}" for g in draft.get("radar", []) if g.get("lab") not in LABS]
    for source in draft.get("health", {}).get("sources", []):
        if source.get("status") not in HEALTH_STATES:
            found.append(f"unknown health state: {source.get('status')}")
    if draft.get("action", {}).get("url") not in {m.get("url") for m in must}:
        found.append("action does not point at a must-read")
    basis = " ".join(f"{m.get('title')} {m.get('blurb')}" for m in must)
    if extra := unsupported_numbers(draft.get("summary", ""), basis):
        found.append(f"summary has numbers that no must-read has: {', '.join(extra)}")
    return found


def node(state: RunState, runtime: Runtime[Context]):
    settings = runtime.context.settings
    draft = assemble(state)
    failures = problems(
        draft,
        known_urls={c["url"] for c in state["candidates"]},
        site_urls={norm_url(s["site"]) for s in settings.sources},
        recent=recent_picks(settings.memory_db, now().date(), settings.pipeline["no_repeat_days"]),
    )
    return {"draft": draft, "failures": failures}


def route(state: RunState) -> str:
    return "keep_previous" if state["failures"] else "publish"
