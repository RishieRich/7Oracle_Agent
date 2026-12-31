"""Code: the path an edition took, for the page. Holds counts and kinds of fault, never an agent's words:
a rejected draft must not reach the page by the back door."""

from collections import Counter

from brief.state import RunState
from brief.tracing import Usage


def trail(state: RunState, usage: Usage | None) -> dict:
    """What the run-wide steps did. Each must-read carries its own `words` and `checks`."""
    return {
        "recalled": len(set(state["covered"].values())),
        "lessons": state["lessons"],
        "posts": len(state["candidates"]),
        "new": sum(post["fresh"] for post in state["candidates"]),
        "ranked": state["ranked"],
        "checks": state.get("checks", []),
        "models": usage.models() if usage else {},
    }


def first_faults(state: RunState) -> Counter:
    """How often each kind of fault was in a first draft. Memory learns from these."""
    texts = [state.get("checks", []), *(item["checks"] for item in state.get("items", []))]
    return Counter(kind for checks in texts if checks for kind in checks[0])
