"""Keeps the documents honest: every criterion has a test, and every rule has a proof that exists."""

import re

from brief.config import ROOT


def read(*patterns: str) -> str:
    return "\n".join(p.read_text(encoding="utf-8") for glob in patterns for p in sorted(ROOT.glob(glob)))


def test_every_acceptance_criterion_has_a_test_and_every_test_a_criterion():
    tables = re.findall(r"## Acceptance criteria\n(.*?)\n## ", read("specs/*.md"), re.S)
    criteria = re.findall(r"^\| ([A-Z]\d+) \|", "\n".join(tables), re.M)
    assert len(criteria) == len(set(criteria))
    claimed = re.findall(r"mark\.spec\(\"(\w+)\"\)", read("tests/*.py"))
    assert set(criteria) == set(claimed)


def test_every_rule_in_the_constitution_has_a_proof_that_exists():
    rules = read("constitution.md").split("\n### ")[1:]
    assert [rule.splitlines()[0] for rule in rules if "Proof:" not in rule] == []
    for path, name in re.findall(r"([\w/]+\.py)::(\w+)", "".join(rules) + read("HARNESS.md", "SECURITY.md")):
        file = next(p for p in (ROOT / path, ROOT / "src/brief" / path) if p.exists())
        assert re.search(rf"(def|class) {name}\b", file.read_text(encoding="utf-8")), f"{path}::{name}"
