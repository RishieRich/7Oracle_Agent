"""Code nodes: the first and the last step of a run. `recall` loads what earlier days left behind,
`learn` stores what today adds. The daily loop is closed here, by memory."""

from collections import Counter
from datetime import date

from langgraph.runtime import Runtime

from brief import memory
from brief.config import now
from brief.state import Context, RunState
from brief.tools.facts import norm_url


def recall(state: RunState, runtime: Runtime[Context]):
    settings, today = runtime.context.settings, now().date()
    rules = settings.pipeline
    faults = memory.frequent_faults(settings.memory_db, today, rules["lesson_days"], rules["lesson_after"])
    return {
        "covered": memory.recent_picks(settings.memory_db, today, rules["no_repeat_days"]),
        "lessons": [fault for fault in faults if fault in settings.lessons],
    }


def learn(state: RunState, runtime: Runtime[Context]):
    """A rejected edition teaches too: its faults are stored, its stories are not."""
    settings, draft = runtime.context.settings, state["draft"]
    today = date.fromisoformat(draft["date"])
    memory.remember_faults(settings.memory_db, Counter(state.get("faults", [])), today)
    if not state["failures"]:
        titles = {norm_url(p["url"]): item["title"] for item in draft["must"] for p in [item, *item["also"]]}
        memory.remember(settings.memory_db, titles, today)
