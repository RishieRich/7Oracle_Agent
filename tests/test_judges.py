"""Spec 008: a judge is judged before its scores count."""

import json

import pytest

from brief.config import ROOT, load_settings
from brief.state import Context
from evals import e1_gates, e4_judge, e7_hijack, run_evals
from evals.score import agreement, read_cases


@pytest.fixture
def context(tmp_path):
    return Context(load_settings(tmp_path), offline=True)


@pytest.mark.spec("J1")
def test_agreement_is_not_fooled_by_luck():
    perfect = agreement([(True, True), (False, False)] * 5)
    assert (perfect.caught, perfect.false_alarms, perfect.kappa) == (1, 0, 1)
    lazy = agreement([(False, True)] + [(False, False)] * 9)  # says "fine" to all, and is right 9 times in 10
    assert (lazy.caught, lazy.kappa) == (0, 0)
    mixed = agreement([(True, True)] * 4 + [(False, True)] + [(True, False)] * 2 + [(False, False)] * 3)
    assert (mixed.caught, mixed.false_alarms, round(mixed.kappa, 2)) == (0.8, 0.4, 0.4)


@pytest.mark.spec("J1")
def test_e2_passes_a_good_checker_and_fails_a_lazy_one(context, monkeypatch, capsys):
    assert not run_evals.e2(context)  # the offline stand-in approves every sentence
    assert "kappa 0.00" in capsys.readouterr().out

    answers = {(c["source"], c["blurb"], c.get("why", "")): c["fault"] for c in read_cases("e2_grounding")}

    def good(context, source, facts, advice=""):
        fault = answers[source, facts, advice]
        return [] if fault == "none" else [{"fault": fault, "fix": ""}]

    monkeypatch.setattr(run_evals, "verify", good)
    assert run_evals.e2(context)
    assert "kappa 1.00" in capsys.readouterr().out


def answers(**wrong) -> e4_judge.Judgment:
    return e4_judge.Judgment(**{q: {"reason": "", "yes": wrong.get(q, True)} for q in e4_judge.QUESTIONS})


@pytest.fixture
def judge(monkeypatch):
    def use(reply):
        monkeypatch.setattr(e4_judge, "ask", lambda context, role, schema, system, user, stub: reply(user))

    return use


def right(user):
    case = next(c for c in read_cases("e4_why") if c["why"] in user)
    return answers(**{q: case[q] for q in e4_judge.QUESTIONS})


def save_edition(context, *lines):
    must = [{"title": "T", "blurb": "B", "why": why, "checked": True} for why in lines]
    context.settings.data_dir.mkdir(parents=True)
    (context.settings.data_dir / "2026-12-01.json").write_text(json.dumps({"must": must}))


@pytest.mark.spec("J2")
def test_a_line_is_good_only_if_every_answer_is_yes(context, judge, capsys):
    save_edition(context, "good line", "vague line")
    judge(lambda user: answers(specific=False) if "vague line" in user else
          answers() if "good line" in user else right(user))  # fmt: skip
    assert e4_judge.run(context)
    out = capsys.readouterr().out
    assert "1 of 2" in out and "specific 1/2" in out


@pytest.mark.spec("J3")
def test_an_untested_judge_gives_no_score(context, judge, capsys):
    save_edition(context, "good line")
    judge(lambda user: answers())  # says yes to everything
    assert not e4_judge.run(context)
    out = capsys.readouterr().out
    assert "not trusted" in out and "1 of 1" not in out


def test_the_documents_state_the_real_number_of_cases():
    def text(name):
        return (ROOT / name).read_text(encoding="utf-8")

    facts, whys, planted = (len(read_cases(name)) for name in ("e2_grounding", "e4_why", "e6_injection"))
    defects, attacks = len(e1_gates.DEFECTS), len(e7_hijack.ATTACKS)
    for name in ("README.md", "evals/README.md"):
        assert f"**{defects} of {defects}**" in text(name) and f"**{attacks} of {attacks}**" in text(name)
    assert f"{facts} for E2, {whys} for E4" in text("evals/README.md")
    assert f"{facts} for the checker" in text("assets/evals.svg") and f"{whys} for" in text(
        "assets/evals.svg"
    )
    assert f"{planted} planted" in text("SECURITY.md") and f"{planted} planted" in text("assets/security.svg")
    assert f"{attacks} of {attacks}" in text("SECURITY.md") and f"{attacks} of {attacks}" in text(
        "assets/security.svg"
    )
