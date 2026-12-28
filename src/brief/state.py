"""What flows through the graph. State is plain dicts so checkpoints stay readable;
Pydantic is used at the model boundary, inside each agent."""

import operator
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Annotated, TypedDict

from langchain_core.callbacks import UsageMetadataCallbackHandler

from brief.config import Settings
from brief.tools import feeds, pages


class RunState(TypedDict, total=False):
    run_id: str
    window_days: int
    candidates: list[dict]
    health: list[dict]
    picks: dict
    items: Annotated[list[dict], operator.add]  # one per must-read, appended by the fan-out
    editorial: dict
    edit_feedback: list[str]
    edit_attempts: int
    draft: dict
    failures: list[str]


class ItemState(TypedDict, total=False):
    """The private slice one must-read works on."""

    candidate: dict
    source_text: str
    limit_note: str
    draft: dict
    feedback: list[str]
    attempts: int
    items: Annotated[list[dict], operator.add]


class ItemOutput(TypedDict):
    items: Annotated[list[dict], operator.add]


@dataclass
class Context:
    """Run-wide dependencies, never checkpointed. Offline runs swap the two fetchers."""

    settings: Settings
    offline: bool = False
    fetch_feed: Callable = feeds.get
    fetch_page: Callable = pages.fetch_text
    usage: UsageMetadataCallbackHandler | None = None
    started: float = field(default_factory=time.time)


def ranked_items(state: RunState) -> list[dict]:
    """Fan-out results, back in the ranker's order."""
    order = [pick["id"] for pick in state["picks"]["must"]]
    return sorted(state.get("items", []), key=lambda item: order.index(item["id"]))
