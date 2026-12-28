"""Writer. Sees one post's text and the reader profile, nothing else."""

from pathlib import Path

from langgraph.runtime import Runtime
from pydantic import BaseModel, Field

from brief.llm import ask
from brief.state import Context, ItemState

PROMPT = (Path(__file__).parent / "prompt.md").read_text(encoding="utf-8")


class Draft(BaseModel):
    blurb: str = Field(description="2 sentences, only facts from SOURCE TEXT")
    why: str = Field(description="1 or 2 sentences: why it matters for the reader's work")


def node(state: ItemState, runtime: Runtime[Context]):
    post, settings = state["candidate"], runtime.context.settings
    user = (
        f"{settings.lesson_text(state['lessons'])}"  # before the source, which is untrusted
        f"READER: {settings.reader_text}\n\nTITLE: {post['title']}\nFROM: {post['source']}, {post['date']}"
        f"\n\nSOURCE TEXT:\n{state['source_text']}"
    )
    if state.get("feedback"):  # the retry loop: show the draft and exactly what was wrong with it
        fixes = "\n- ".join(problem["fix"] for problem in state["feedback"])
        user += f"\n\nYour last blurb failed the fact check:\n{state['draft']['blurb']}\nFix:\n- {fixes}"

    def stub():
        why = f"It touches {settings.reader['interests'][0]}, one of your interests."
        return Draft(blurb=post["summary"] or post["title"], why=why)

    draft = ask(runtime.context, "writer", Draft, PROMPT, user, stub=stub)
    return {"draft": draft.model_dump(), "attempts": state.get("attempts", 0) + 1}
