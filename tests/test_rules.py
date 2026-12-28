"""Rules from constitution.md that a test can hold."""

import pytest

from evals import e1_gates


@pytest.mark.spec("B8")
def test_a_clean_draft_passes_the_gate():
    assert e1_gates.check(e1_gates.GOOD) == []


@pytest.mark.spec("B8")
def test_the_gate_catches_every_planted_defect():
    assert [name for name, caught in e1_gates.run() if not caught] == []
