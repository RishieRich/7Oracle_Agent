# Constitution

The rules this system keeps. Each names the code or test that proves it. A rule with no proof is deleted.
`tests/test_spec.py` checks that every proof named here exists.

## What must never happen

- A link, date or number on the page that no source supplied (rules 1, 2, 3)
- A claim published after it failed its check (rules 3, 6)
- A good page replaced by a broken one (rule 5)
- A key in the repository or a log (rule 9)
- An attacker's link on the page (rules 2, 13)

## Rules

### 1. Code owns facts, agents own judgment
Links, dates, source names and health come from code. Agents only choose and write.
Proof: `nodes/gate.py::assemble` builds every fact on the page from collected posts.

### 2. Agents return IDs, never links
Proof: `agents/rank/agent.py::sanitize` drops unknown IDs; the gate rejects any link no feed supplied
(`evals/e1_gates.py`, "invented link").

### 3. No agent output goes out unchecked
Every reply must match a schema. Everything written for the page also passes a number check in code and a
support check by a model from a different family than the writer.
Proof: `agents/check/agent.py::verify`; `tests/test_graph.py::test_an_unsupported_why_is_never_published`;
`tests/test_suites.py::test_checker_is_a_different_model_family_from_writer`.

### 4. Each agent sees only its slice
The ranker sees one line per post. A writer sees one post. The editor sees the finished items.
The writer and the editor also get the lessons in use.
Proof: `graph.py::fan_out` sends one post to each review; `state.py::ItemState` is all it has.

### 5. Publishing fails closed
A draft that breaks a rule keeps the previous page and is written to the run log.
Proof: `tests/test_graph.py::test_a_failed_gate_keeps_the_previous_page`;
`tests/test_harness.py::test_nothing_is_published_without_the_gate`.

### 6. Loops are bounded, and a failed draft is never published
Proof: `tests/test_graph.py::test_a_bad_blurb_is_rewritten_twice_then_replaced` and
`tests/test_graph.py::test_bad_editor_text_is_rewritten_twice_then_replaced`.

### 7. The core runs without keys
Proof: `python -m brief run --offline`, run by CI on every push.

### 8. Models are configuration
A suite in `config/models/` names them, and every suite is held to rule 3. No model ID is written in Python.
Proof: `tests/test_suites.py::test_no_model_id_is_written_in_python`.

### 9. Secrets never enter source control or logs
Proof: `.gitignore` covers `.env`; workflows read GitHub secrets only.

### 10. Done means demonstrated
Proof: `HANDOFF.md` separates what was run from what was not.

### 11. Spec first, then a failing test, then code
Each acceptance criterion in `specs/` has an ID, and at least one test claims it.
Proof: `tests/test_spec.py::test_every_acceptance_criterion_has_a_test_and_every_test_a_criterion`.

### 12. The system learns only what a person wrote
Memory decides when a lesson is used, never what it says. Text from a feed or a model is never stored as an
instruction.
Proof: `tests/test_harness.py::test_memory_keeps_no_text_that_could_become_an_instruction`.

### 13. Assume an agent can be fooled
Agents hold no keys and no tools. What must never be published is stopped by code, not by a model's good sense.
Proof: `evals/e7_hijack.py::held`, run by CI on every push.

### 14. A judge is tested before its scores count
Proof: `evals/e4_judge.py::can_be_trusted`; `tests/test_judges.py::test_an_untested_judge_gives_no_score`.
