"""Checker. Code checks numbers, then a model from another family checks every sentence.
Used twice: on each must-read, and on the editor's text."""

from pathlib import Path

from langgraph.runtime import Runtime
from pydantic import BaseModel, Field

from brief.llm import ask
from brief.state import Context, ItemState
from brief.tools.facts import unsupported_numbers

PROMPT = (Path(__file__).parent / "prompt.md").read_text(encoding="utf-8")


class Claim(BaseModel):
    sentence: str
    supported: bool
    reason: str = Field(description="Short: why it is or is not supported")


class Verdict(BaseModel):
    claims: list[Claim] = Field(description="One entry per sentence of FACTS and of ADVICE")


def verify(context: Context, source: str, facts: str, advice: str = "") -> list[str]:
    """Problems found. An empty list means the text passed. `advice` may hold opinions, `facts` may not."""
    reader = context.settings.reader_text
    bad = unsupported_numbers(facts, source) + unsupported_numbers(advice, f"{source} {reader}")
    if bad:  # no need to spend tokens
        return [f"the number {n} is not in the source" for n in bad]

    def stub():
        return Verdict(claims=[Claim(sentence=facts, supported=True, reason="offline")])

    user = f"READER: {reader}\n\nSOURCE:\n{source}\n\nFACTS:\n{facts}\n\nADVICE:\n{advice or '(none)'}"
    verdict = ask(context, "checker", Verdict, PROMPT, user, stub=stub)
    if not verdict.claims:
        return ["the checker returned no verdict"]
    return [f"unsupported: {c.sentence} ({c.reason})" for c in verdict.claims if not c.supported]


def node(state: ItemState, runtime: Runtime[Context]):
    draft = state["draft"]
    return {"feedback": verify(runtime.context, state["source_text"], draft["blurb"], draft["why"])}


def route(state: ItemState, runtime: Runtime[Context]) -> str:
    """The inner loop: rewrite while the check fails and retries remain."""
    retry = state["feedback"] and state["attempts"] <= runtime.context.settings.pipeline["max_rewrites"]
    return "write" if retry else "finish"
