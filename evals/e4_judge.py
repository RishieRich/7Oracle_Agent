"""E4: a model judges the "why it matters" lines, after it has been judged itself.

The judge is the checker's model, so it comes from a different family than the writer it marks."""

import json
from collections import Counter
from pathlib import Path

from pydantic import BaseModel, Field

from brief.llm import ask, fence
from brief.state import Context
from evals.score import agreement, read_cases

PROMPT = Path(__file__).with_suffix(".md").read_text(encoding="utf-8")
QUESTIONS = ("specific", "relevant", "plain")
TRUSTED = 0.6  # the kappa a judge needs on every question. A common rule of thumb, not a standard
EDITIONS = 7
# The labelled lines were written for this reader, so they stay valid when config/reader.yaml changes.
LABEL_READER = (
    "AI architect who builds enterprise agents. Interests: agents, evals, governance, life sciences."
)


class Answer(BaseModel):
    reason: str = Field(description="One short sentence, before the answer")
    yes: bool


class Judgment(BaseModel):
    specific: Answer
    relevant: Answer
    plain: Answer


def judge(context: Context, reader: str, item: dict) -> dict[str, bool]:
    def stub():
        return Judgment(**dict.fromkeys(QUESTIONS, Answer(reason="offline", yes=True)))

    post = fence(f"{item['title']}\n{item['blurb']}")
    user = f"READER: {reader}\n\nPOST:\n{post}\n\nWHY IT MATTERS:\n{fence(item['why'])}"
    verdict = ask(context, "checker", Judgment, PROMPT, user, stub=stub)
    return {question: getattr(verdict, question).yes for question in QUESTIONS}


def can_be_trusted(context: Context) -> bool:
    """Compare the judge with the labels, one question at a time."""
    cases = read_cases("e4_why")
    answers = [judge(context, LABEL_READER, case) for case in cases]
    trusted = True
    for question in QUESTIONS:
        pairs = [(not got[question], not case[question]) for got, case in zip(answers, cases, strict=True)]
        score = agreement(pairs)
        print(f"  judge on '{question}': {score}")
        trusted &= score.kappa >= TRUSTED
    return trusted


def run(context: Context) -> bool:
    if not can_be_trusted(context):
        print(f"E4 why-quality: the judge is not trusted yet (needs kappa {TRUSTED} on each), so no score")
        return False
    paths = sorted(context.settings.data_dir.glob("????-??-??.json"))[-EDITIONS:]
    editions = [json.loads(path.read_text(encoding="utf-8")) for path in paths]
    lines = [item for edition in editions for item in edition["must"] if item["checked"]]
    if not lines:
        print("E4 why-quality: the judge agrees with the labels. No published lines to score yet")
        return True
    answers = [judge(context, context.settings.reader_text, item) for item in lines]
    yes = Counter(question for answer in answers for question in QUESTIONS if answer[question])
    parts = ", ".join(f"{question} {yes[question]}/{len(lines)}" for question in QUESTIONS)
    good = sum(all(answer.values()) for answer in answers)
    print(f"E4 why-quality: {good} of {len(lines)} lines pass all three questions ({parts}). Report only")
    return True
