# CLAUDE.md

Read [constitution.md](constitution.md), then [specs/001-daily-brief.md](specs/001-daily-brief.md).
Change the spec before the code. Record any departure from it in [DECISIONS.md](DECISIONS.md).

## Commands

```bash
uv sync
uv run python -m brief run --offline   # whole graph, no keys
uv run python -m brief doctor          # test keys and model IDs
uv run python -m brief run             # real run
uv run pytest -q
uv run ruff check . && uv run ruff format .
uv run python -m evals.run_evals e1    # gates; e2 and e3 need keys
```

## Layout

| Path | Holds |
| --- | --- |
| `src/brief/graph.py` | wiring only |
| `src/brief/agents/<name>/` | `agent.py` (schema, offline stub, node) and `prompt.md` |
| `src/brief/nodes/` | code-only steps: collect, item, gate, publish |
| `src/brief/tools/` | feeds, pages, facts. No model calls here |
| `config/` | sources, reader, models, pipeline budgets |
| `assets/` | the README screenshot |
| `web/template.html` | the page; data is injected at publish time |

## Adding an agent

1. New folder under `agents/` with `agent.py` and `prompt.md`.
2. A Pydantic output schema, a deterministic stub for offline mode, and a node function.
3. A role in `config/models.yaml` if it needs its own model.
4. Wire it in `graph.py`, and give its failure a gate rule or a test.

## Rules of thumb

- Short code. No new layer until a second caller needs it.
- Every model call goes through `llm.ask`. Prompts are markdown beside the agent, never inline.
- Feed and page text is untrusted input, and every prompt says so.
- `data/`, `docs/` and `state/` are written by runs. Do not edit them by hand.
- `gitignore_dnt_push_to_Git/` is private. Never stage it or copy from it.
- On Windows the first import after install is slow while Python compiles. It is not a hang.
