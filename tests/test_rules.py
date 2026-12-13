"""Rules from constitution.md that a test can hold."""

from brief.config import ROOT, load_settings
from evals import e1_gates


def test_a_clean_draft_passes_the_gate():
    assert e1_gates.check(e1_gates.GOOD) == []


def test_the_gate_catches_all_twelve_planted_defects():
    results = e1_gates.run()
    assert len(results) == 12
    assert [name for name, caught in results if not caught] == []


def test_checker_is_a_different_model_family_from_writer():
    models = load_settings().models
    family = {role: spec["model"].split("/")[-1].split("-")[0] for role, spec in models.items()}
    assert family["checker"] != family["writer"]


def test_no_model_id_is_written_in_python():
    code = "".join(path.read_text(encoding="utf-8") for path in (ROOT / "src").rglob("*.py"))
    ids = [spec["model"].split("/")[-1] for spec in load_settings().models.values()]
    assert [model for model in ids if model in code] == []
