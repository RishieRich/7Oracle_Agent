"""Editor. Sees only the checked items, and writes the framing around them."""

from pathlib import Path

from langgraph.runtime import Runtime
from pydantic import BaseModel, Field

from brief.llm import ask
from brief.state import Context, RunState, ranked_items

PROMPT = (Path(__file__).parent / "prompt.md").read_text(encoding="utf-8")


class Editorial(BaseModel):
    summary: str
    action_title: str
    action_text: str
    must_index: int = Field(description="Number of the item the action uses, from 0")
    thought: str


def node(state: RunState, runtime: Runtime[Context]):
    items = ranked_items(state)
    if not items:
        return {"editorial": {}}
    user = "\n\n".join(
        f"{i}. {m['title']} ({m['source']})\n{m['blurb']}\nWhy: {m['why']}" for i, m in enumerate(items)
    )

    def stub():
        return Editorial(
            summary="Offline sample edition, built from saved posts.",
            action_title="Read the top post",
            action_text=f'Open "{items[0]["title"]}" and write down one thing to try.',
            must_index=0,
            thought="",
        )

    return {"editorial": ask(runtime.context, "writer", Editorial, PROMPT, user, stub=stub).model_dump()}
