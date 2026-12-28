"""Shared by the evals: reading cases, and scoring a judge against labels."""

import json
from typing import NamedTuple

from brief.config import ROOT


def read_cases(name: str) -> list[dict]:
    lines = (ROOT / "evals" / f"{name}.jsonl").read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


class Agreement(NamedTuple):
    caught: float  # share of bad text the judge flagged
    false_alarms: float  # share of good text it flagged
    kappa: float  # agreement beyond luck: 1 is perfect, 0 is what guessing would give

    def __str__(self) -> str:
        return f"{self.caught:.0%} caught, {self.false_alarms:.0%} false alarms, kappa {self.kappa:.2f}"


def agreement(pairs: list[tuple[bool, bool]]) -> Agreement:
    """`pairs` holds (the judge flagged it, it is bad). Both good and bad cases are needed."""
    total, bad = len(pairs), sum(is_bad for _, is_bad in pairs)
    flagged = sum(flag for flag, _ in pairs)
    hits = sum(flag and is_bad for flag, is_bad in pairs)
    agreed = sum(flag == is_bad for flag, is_bad in pairs) / total
    luck = (flagged * bad + (total - flagged) * (total - bad)) / total**2
    return Agreement(hits / bad, (flagged - hits) / (total - bad), (agreed - luck) / (1 - luck))
