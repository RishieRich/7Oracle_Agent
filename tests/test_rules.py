"""Rules from constitution.md that a test can hold."""

from brief.config import ROOT, load_settings
from evals import e1_gates


def test_a_clean_draft_passes_the_gate():
    assert e1_gates.check(e1_gates.GOOD) == []


def test_the_gate_catches_all_twelve_planted_defects():
    results = e1_gates.run()
    assert len(results) == 12
    assert [name for name, caught in results if not caught] == []


def model_names(role: str) -> list[str]:
    """The role's model and its backup, without the publisher prefix."""
    spec = load_settings().models[role]
    return [s["model"].split("/")[-1] for s in (spec, spec.get("backup")) if s]


def test_checker_is_a_different_model_family_from_writer():
    writer, checker = ({name.split("-")[0] for name in model_names(role)} for role in ("writer", "checker"))
    assert not writer & checker


def test_no_model_id_is_written_in_python():
    code = "".join(path.read_text(encoding="utf-8") for path in (ROOT / "src").rglob("*.py"))
    ids = [name for role in load_settings().models for name in model_names(role)]
    assert [model for model in ids if model in code] == []
