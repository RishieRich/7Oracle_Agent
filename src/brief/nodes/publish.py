"""Code nodes: write the page, data and run log. A rejected draft never replaces a good page."""

import json
import os
import re
import time
from base64 import b64encode
from hashlib import sha256

from langgraph.runtime import Runtime

from brief.config import ROOT, Settings, now
from brief.nodes.trail import first_faults, trail
from brief.state import Context, RunState


def write_text(path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def write_json(path, data) -> None:
    write_text(path, json.dumps(data, ensure_ascii=False, indent=1))


def render(template: str, sources: list, data: dict, repo_url: str = "") -> str:
    def embed(value):
        return json.dumps(value, ensure_ascii=False).replace("<", "\\u003c")  # cannot close the tag

    # the browser runs this one script and nothing else, whatever ends up in the data
    script = re.search(r"<script>(.*?)</script>", template, re.S)[1]
    digest = b64encode(sha256(script.encode()).digest()).decode()
    template = template.replace("__SCRIPT_HASH__", f"sha256-{digest}")
    page = template.replace("__BRIEF_CONFIG__", embed({"sources": sources, "repo_url": repo_url}))
    return page.replace("__BRIEF_DATA__", embed(data))


def write_page(settings: Settings, name: str, data: dict) -> None:
    repo = os.getenv("GITHUB_REPOSITORY")  # set by GitHub Actions
    template = (ROOT / "web" / "template.html").read_text(encoding="utf-8")
    page = render(template, settings.sources, data, f"https://github.com/{repo}" if repo else "")
    write_text(settings.docs_dir / name, page)


def saved_editions(settings: Settings) -> list[dict]:
    """Every published edition, newest first."""
    paths = sorted(settings.data_dir.glob("????-??-??.json"), reverse=True)
    return [json.loads(path.read_text(encoding="utf-8")) for path in paths]


def write_latest(settings: Settings, runs: list[dict]) -> None:
    """The front page: the newest edition, the run log, and a list of the editions before it."""
    latest, *earlier = saved_editions(settings)
    latest.pop("candidates")
    editions = [
        {"date": edition["date"], "title": edition["must"][0]["title"], "count": len(edition["must"])}
        for edition in earlier
        if (settings.docs_dir / f"{edition['date']}.html").exists()
    ]
    write_page(settings, "index.html", latest | {"runs": runs, "editions": editions})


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
        "faults": dict(first_faults(state)),
        "lessons": state["lessons"],
        "failures": state.get("failures", []),
    }
    runs = [run, *runs][:14]
    write_json(path, runs)
    return runs


def publish(state: RunState, runtime: Runtime[Context]):
    settings = runtime.context.settings
    draft = state["draft"] | {"trail": trail(state, runtime.context.usage)}
    runs = record_run(runtime.context, state, "published")
    write_json(settings.data_dir / f"{draft['date']}.json", draft | {"candidates": state["candidates"]})
    write_page(settings, f"{draft['date']}.html", draft | {"archived": True})
    write_latest(settings, runs)


def keep_previous(state: RunState, runtime: Runtime[Context]):
    settings = runtime.context.settings
    runs = record_run(runtime.context, state, "kept previous")
    write_json(settings.state_dir / "rejected.json", state["draft"])  # to debug what failed
    if saved_editions(settings):
        write_latest(settings, runs)
