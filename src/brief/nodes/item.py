"""Code steps around one must-read: gather its source text, then settle the final entry."""

from textwrap import shorten

from langgraph.runtime import Runtime

from brief.state import Context, ItemState
from brief.tools.facts import unsupported_numbers


def load(state: ItemState, runtime: Runtime[Context]):
    post = state["candidate"]
    page = runtime.context.fetch_page(post["url"], runtime.context.settings.pipeline["page_chars"])
    note = ""
    if not page:
        what = "feed's description" if post["summary"] else "title"
        note = f"Only the {what} was available, so this is based on it."
    text = "\n".join(filter(None, [post["title"], post["summary"], page]))
    return {"source_text": text, "limit_note": note}


def finish(state: ItemState):
    post, draft = state["candidate"], state["draft"]
    passed = not state["feedback"]
    if passed:
        blurb, why, note = draft["blurb"], draft["why"], state["limit_note"]
    else:  # a draft that failed is never published: fall back to the source's own words
        blurb = shorten(post["summary"], 220, placeholder=" …") or post["title"]
        why = state["reason"]
        if unsupported_numbers(why, state["source_text"]):
            why = "Ranked for your interests."
        note = "A summary could not be verified, so this is the source's own description."
    item = {key: post[key] for key in ("id", "title", "url", "source", "date")}
    item |= {
        "lab": "others" if post["group"] == "people" else post["group"],
        "blurb": blurb,
        "why": why,
        "checked": passed,
        "thin": bool(note),
        "note": note,
        "rewrites": state["attempts"] - 1,
    }
    return {"items": [item]}
