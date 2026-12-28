"""Code nodes: write the page, data and run log. A rejected draft never replaces a good page."""

import json
import os
import time
from datetime import date

from langgraph.runtime import Runtime

from brief.config import ROOT, Settings, now
from brief.memory import remember
from brief.state import Context, RunState
from brief.tools.facts import norm_url


def write_text(path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def write_json(path, data) -> None:
    write_text(path, json.dumps(data, ensure_ascii=False, indent=1))


def render(template: str, sources: list, data: dict, repo_url: str = "") -> str:
    def embed(value):
        return json.dumps(value, ensure_ascii=False).replace("<", "\\u003c")  # cannot close the tag

    page = template.replace("__BRIEF_CONFIG__", embed({"sources": sources, "repo_url": repo_url}))
    return page.replace("__BRIEF_DATA__", embed(data))


def write_page(settings: Settings, data: dict) -> None:
    repo = os.getenv("GITHUB_REPOSITORY")  # set by GitHub Actions
    template = (ROOT / "web" / "template.html").read_text(encoding="utf-8")
    page = render(template, settings.sources, data, f"https://github.com/{repo}" if repo else "")
    write_text(settings.docs_dir / "index.html", page)


def record_run(context: Context, state: RunState, status: str) -> list[dict]:
    """data/runs.json is the one record of what each run did."""
    path = context.settings.data_dir / "runs.json"
    runs = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    health, items = state["health"], state.get("items", [])
    used = context.usage.usage_metadata.values() if context.usage else []
    run = {
        "at": now().strftime("%d %b %Y, %H:%M IST"),
        "status": status,
        "models": context.settings.suite,
        "feeds_ok": sum(h["status"] != "failed" for h in health),
        "feeds_total": len(health),
        "feeds_fresh": sum(h["status"] in ("ok", "partial") for h in health),
        "posts": sum(h["new"] for h in health),
        "seconds": round(time.time() - context.started),
        "tokens": sum(model["total_tokens"] for model in used),
        "rewrites": sum(i["rewrites"] for i in items) + max(state.get("edit_attempts", 0) - 1, 0),
        "thin": sum(item["thin"] for item in items),
        "failures": state.get("failures", []),
    }
    runs = [run, *runs][:14]
    write_json(path, runs)
    return runs


def publish(state: RunState, runtime: Runtime[Context]):
    settings, draft = runtime.context.settings, state["draft"]
    runs = record_run(runtime.context, state, "published")
    write_json(settings.data_dir / f"{draft['date']}.json", draft | {"candidates": state["candidates"]})
    write_page(settings, draft | {"runs": runs})
    titles = {
        norm_url(post["url"]): item["title"] for item in draft["must"] for post in [item, *item["also"]]
    }
    remember(settings.memory_db, titles, date.fromisoformat(draft["date"]))


def keep_previous(state: RunState, runtime: Runtime[Context]):
    settings = runtime.context.settings
    runs = record_run(runtime.context, state, "kept previous")
    write_json(settings.state_dir / "rejected.json", state["draft"])  # to debug what failed
    editions = sorted(settings.data_dir.glob("????-??-??.json"))
    if editions:
        previous = json.loads(editions[-1].read_text(encoding="utf-8"))
        previous.pop("candidates", None)
        write_page(settings, previous | {"runs": runs})
