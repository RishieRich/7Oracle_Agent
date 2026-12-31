# CLAUDE.md

Read [constitution.md](constitution.md), then the specs in [specs/](specs/). [HARNESS.md](HARNESS.md) explains how the parts fit, and
[SECURITY.md](SECURITY.md) what an attacker may try.

## How a change is made

1. **Spec.** Add or change a criterion in `specs/`, with an ID. A new feature gets a new spec file.
2. **Red.** Write a test marked `@pytest.mark.spec("ID")` and see it fail.
3. **Green.** Write the least code that passes, then tidy it.
4. **Prove.** Run the tests, lint, the offline run, `e1` and `e7`. Show the output.
5. **Review.** Show the diff. Record any departure from the spec in [DECISIONS.md](DECISIONS.md).

A person reads every line of a change to `constitution.md`, `nodes/gate.py`, `agents/check/`,
`tools/facts.py`, `tools/web.py`, `llm.py` or `.github/`. These are what keep bad output off the page.

## Commands

```bash
uv sync
uv run python -m brief run --offline   # whole graph, no keys
uv run python -m brief doctor          # test keys and model IDs
uv run python -m brief run             # real run
uv run pytest -q
uv run ruff check . && uv run ruff format .
uv run python -m evals.run_evals e1 e7 # these need no keys; the others do
```

## Layout

| Path | Holds |
| --- | --- |
| `src/brief/graph.py` | wiring only |
| `src/brief/agents/<name>/` | `agent.py` (schema, offline stub, node) and `prompt.md` |
| `src/brief/nodes/` | code-only steps: memory, collect, item, gate, trail, publish |
| `src/brief/tools/` | web (the only way out), feeds, pages, facts. No model calls here |
| `config/` | sources, reader, lessons, pipeline budgets, and `models/` with one file per suite |
| `assets/` | the README screenshot and pictures. The pictures are SVG: edit their text by hand |
| `web/template.html` | the page; data is injected at publish time |

## Adding an agent

1. New folder under `agents/` with `agent.py` and `prompt.md`.
2. A Pydantic output schema, a deterministic stub for offline mode, and a node function.
3. A role in every suite in `config/models/` if it needs its own model.
4. Wire it in `graph.py`, and give its failure a gate rule or a test.
5. Add it to `evals/e7_hijack.py`: what if it obeys an attacker?

## Rules of thumb

- Short code. No new layer until a second caller needs it.
- Every model call goes through `llm.ask`. Prompts are markdown beside the agent, never inline.
- Feed and page text is untrusted. Fetch it with `tools/web.py`, and put it in a prompt only inside `llm.fence`.
- `data/`, `docs/` and `state/` are written by runs. Do not edit them by hand.
- `gitignore_dnt_push_to_Git/` is private. Never stage it or copy from it.
- On Windows the first import after install is slow while Python compiles. It is not a hang.
