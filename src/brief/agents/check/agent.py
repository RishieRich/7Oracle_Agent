"""Checker. Code checks numbers, then a model from another family checks every sentence.
Used twice: on each must-read, and on the editor's text."""

import re
from pathlib import Path
from typing import Literal

from langgraph.runtime import Runtime
from pydantic import BaseModel, Field

from brief.llm import ask, fence
from brief.state import Context, ItemState
from brief.tools.facts import has_link, unsupported_numbers

PROMPT = (Path(__file__).parent / "prompt.md").read_text(encoding="utf-8")


class Claim(BaseModel):
    sentence: str
    supported: bool
    fault: Literal["none", "added", "stretched", "attribution", "other"]
    reason: str = Field(description="Short: why it is or is not supported")


class Verdict(BaseModel):
    claims: list[Claim] = Field(description="One entry per sentence of FACTS and of ADVICE")


def verify(context: Context, source: str, facts: str, advice: str = "") -> list[dict]:
    """Problems found, each with its kind and what to fix. An empty list means the text passed.
    `advice` may hold opinions, `facts` may not."""
    if has_link(f"{facts} {advice}"):
        return [problem("other", "remove the link: code adds the links")]
    reader = context.settings.reader_text
    bad = unsupported_numbers(facts, source) + unsupported_numbers(advice, f"{source} {reader}")
    if bad:  # no need to spend tokens
        return [problem("number", f"the number {n} is not in the source") for n in bad]

    def stub():
        return Verdict(
            claims=[Claim(sentence=f"{facts} {advice}", supported=True, fault="none", reason="offline")]
        )

    user = f"READER: {reader}\n\nSOURCE:\n{fence(source)}\n\nFACTS:\n{fence(facts)}"
    user += f"\n\nADVICE:\n{fence(advice or '(none)')}"
    verdict = ask(context, "checker", Verdict, PROMPT, user, stub=stub)
    if not verdict.claims:
        return [problem("other", "the checker returned no verdict")]
    faults = [
        problem("other" if c.fault == "none" else c.fault, f"unsupported: {c.sentence} ({c.reason})")
        for c in verdict.claims
        if not c.supported
    ]
    skipped = unjudged(f"{facts} {advice}", verdict)
    return faults or [problem("other", f"the checker did not judge: {sentence}") for sentence in skipped]


def unjudged(text: str, verdict: Verdict) -> list[str]:
    """Sentences missing from the verdict. A page can trick the checker into judging text of its own."""

    def words(part: str) -> set[str]:
        return set(re.findall(r"\w+", part.lower()))

    judged = [words(claim.sentence) for claim in verdict.claims]
    sentences = [s for s in re.split(r"(?<=[.!?])\s+", text.strip()) if words(s)]
    return [s for s in sentences if not any(len(words(s) & seen) >= 0.7 * len(words(s)) for seen in judged)]


def problem(fault: str, fix: str) -> dict:
    return {"fault": fault, "fix": fix}


def kinds(feedback: list[dict], attempt: int) -> list[str]:
    """What memory learns from a check: each kind once, and first drafts only."""
    return sorted({p["fault"] for p in feedback}) if attempt == 1 else []


def node(state: ItemState, runtime: Runtime[Context]):
    draft = state["draft"]
    feedback = verify(runtime.context, state["source_text"], draft["blurb"], draft["why"])
    return {"feedback": feedback, "faults": kinds(feedback, state["attempts"])}


def route(state: ItemState, runtime: Runtime[Context]) -> str:
    """The inner loop: rewrite while the check fails and retries remain."""
    retry = state["feedback"] and state["attempts"] <= runtime.context.settings.pipeline["max_rewrites"]
    return "write" if retry else "finish"
