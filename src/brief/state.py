"""What flows through the graph. State is plain dicts so checkpoints stay readable;
Pydantic is used at the model boundary, inside each agent."""

import itertools
import operator
import time
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from typing import Annotated, TypedDict

from brief.config import Settings
from brief.tools import feeds, pages
from brief.tracing import Usage


class RunState(TypedDict, total=False):
    run_id: str
    covered: dict[str, str]  # recent stories, link -> title
    lessons: list[str]  # kinds of fault whose lesson is in use
    window_days: int
    candidates: list[dict]
    health: list[dict]
    picks: dict
    items: Annotated[list[dict], operator.add]  # one per must-read, appended by the fan-out
    ranked: int  # posts the ranker read
    checks: Annotated[list[list[str]], operator.add]  # kinds of fault in each editor's draft, in order
    editorial: dict
    edit_feedback: list[dict]
    edit_attempts: int
    draft: dict
    failures: list[str]


class ItemState(TypedDict, total=False):
    """The private slice one must-read works on."""

    candidate: dict
    lessons: list[str]
    source_text: str
    words: int  # read from the post's page
    limit_note: str
    draft: dict
    feedback: list[dict]  # from the checker: {"fault": kind, "fix": what is wrong}
    attempts: int
    checks: Annotated[list[list[str]], operator.add]  # kinds of fault in each draft, in order
    items: Annotated[list[dict], operator.add]


class ItemOutput(TypedDict):
    items: Annotated[list[dict], operator.add]


class BudgetSpent(RuntimeError):
    """The run asked for more model calls than it is allowed."""


@dataclass
class Context:
    """Run-wide dependencies, never checkpointed. Offline runs swap the two fetchers."""

    settings: Settings
    offline: bool = False
    fetch_feed: Callable = feeds.get
    fetch_page: Callable = pages.fetch_text
    usage: Usage | None = None
    started: float = field(default_factory=time.time)
    max_calls: int | None = None  # evals have no limit
    calls: Iterator[int] = field(default_factory=lambda: itertools.count(1))

    def spend_call(self) -> None:
        if self.max_calls is not None and next(self.calls) > self.max_calls:
            raise BudgetSpent(f"over {self.max_calls} model calls")


def ranked_items(state: RunState) -> list[dict]:
    """Fan-out results, back in the ranker's order."""
    order = state["picks"]["must_ids"]
    return sorted(state.get("items", []), key=lambda item: order.index(item["id"]))
