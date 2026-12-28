"""Editor. Sees only the finished items, and writes the framing around them. `proof` sends that text to
the checker, with the same bounded rewrite loop a must-read gets."""

from pathlib import Path

from langgraph.runtime import Runtime
from pydantic import BaseModel, Field

from brief.agents.check.agent import kinds, verify
from brief.llm import ask, fence
from brief.state import Context, RunState, ranked_items

PROMPT = (Path(__file__).parent / "prompt.md").read_text(encoding="utf-8")


class Editorial(BaseModel):
    summary: str
    action_title: str
    action_text: str
    must_index: int = Field(description="Number of the item the action uses, from 0")
    thought: str


def as_text(items: list[dict]) -> str:
    """What the editor writes from, and what its text is checked against."""
    return "\n\n".join(
        f"{i}. {m['title']} ({m['source']})\n{m['blurb']}\nWhy: {m['why']}" for i, m in enumerate(items)
    )


def plain(items: list[dict]) -> Editorial:
    """Safe wording made by code: the offline stand-in, and the fallback when the editor keeps failing."""
    top = items[0]["title"]
    return Editorial(
        summary=f"Top of the list today: {top}",
        action_title="Read the top post",
        action_text=f'Open "{top}" and write down one thing to try.',
        must_index=0,
        thought="",
    )


def node(state: RunState, runtime: Runtime[Context]):
    items = ranked_items(state)
    if not items:
        return {"editorial": {}}
    system = PROMPT + runtime.context.settings.lesson_text(state["lessons"])
    user = fence(as_text(items))
    if state.get("edit_feedback"):
        fixes = "\n- ".join(problem["fix"] for problem in state["edit_feedback"])
        user += (
            f"\n\nYour last version failed the fact check:\n{fence(str(state['editorial']))}\nFix:\n- {fixes}"
        )
    editorial = ask(runtime.context, "writer", Editorial, system, user, stub=lambda: plain(items))
    return {"editorial": editorial.model_dump(), "edit_attempts": state.get("edit_attempts", 0) + 1}


def proof(state: RunState, runtime: Runtime[Context]):
    items, text = ranked_items(state), state["editorial"]
    if not items:
        return {"edit_feedback": []}
    advice = "\n".join(filter(None, [text["action_title"], text["action_text"], text["thought"]]))
    feedback = verify(runtime.context, as_text(items), text["summary"], advice)
    learned = {"faults": kinds(feedback, state["edit_attempts"])}
    if feedback and state["edit_attempts"] > runtime.context.settings.pipeline["max_rewrites"]:
        return {"editorial": plain(items).model_dump(), "edit_feedback": []} | learned
    return {"edit_feedback": feedback} | learned


def route(state: RunState) -> str:
    return "edit" if state["edit_feedback"] else "gate"
