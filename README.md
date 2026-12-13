# 7Oracle Agent: Frontier Brief

A daily AI news brief written by a small multi-agent system you can watch and test.
Code collects the facts and enforces the rules, agents rank, write and edit, a model from another family
checks every blurb, and nothing is published unless it passes the gate.

Built as a tutorial project with **LangGraph**, **LangChain**, and **Langfuse** or **LangSmith**.

```mermaid
flowchart LR
  collect --> rank --> load
  subgraph review ["review: one per must-read, in parallel"]
    load --> write --> check
    check -- "failed, max 2" --> write
    check --> finish
  end
  finish --> edit --> gate
  gate -- pass --> publish
  gate -- fail --> keep["keep yesterday's page"]
```

## Try it, no keys needed

You need Python 3.11+ and [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/RishieRich/7Oracle_Agent
cd 7Oracle_Agent
uv sync
uv run python -m brief run --offline
```

This runs the whole graph on saved sample posts with stand-in models, and writes
`build/offline/docs/index.html`.

## Real run

1. Copy `.env.example` to `.env` and add `GEMINI_API_KEY` and `GROQ_API_KEY` (both have free tiers).
2. `uv run python -m brief doctor` proves the keys and model IDs work.
3. `uv run python -m brief run` writes `docs/index.html`.
4. `uv run python -m http.server 8000 -d docs` then open <http://localhost:8000>.

If a run stops part way (a rate limit, say), it prints a `--resume` command that continues from the last step.

## See the traces

Put the `LANGFUSE_*` values in `.env`, or `LANGSMITH_TRACING=true` with `LANGSMITH_API_KEY`. No code change.
Each run is one trace, with a span per step and model calls named `fast`, `writer` and `checker`.

## What to study

| Idea | Where |
| --- | --- |
| Graph engineering: fixed order, `Send` fan-out, conditional edges | `src/brief/graph.py` |
| Harness engineering: state slices, structured output, retries, IDs | `src/brief/llm.py`, `src/brief/agents/` |
| Loop engineering: write and check, the daily run, evals | `graph.py::build_review`, `.github/workflows/` |
| Three kinds of memory | `state.py`, `runner.py`, `memory.py` |
| Guardrails in code | `nodes/gate.py`, `tools/facts.py` |

## Layout

```
config/          sources, reader profile, models, budgets
src/brief/
  graph.py       wiring only
  agents/        rank/  write/  check/  edit/   (agent.py + prompt.md)
  nodes/         collect, item, gate, publish   (code only)
  tools/         feeds, pages, facts
web/             the page template
evals/  tests/   fixtures/  specs/
```

## Change its behaviour

| To change | Edit |
| --- | --- |
| Who it is for | `config/reader.yaml` |
| Models | `config/models.yaml` |
| Window, budgets, retries | `config/pipeline.yaml` |
| How an agent writes | its `prompt.md` |
| Sources | `uv run python -m brief add-source --id x --name "X" --group others --site https://... --feed https://...` |

## Deploy on GitHub

1. Settings, Secrets and variables, Actions: add `GEMINI_API_KEY`, `GROQ_API_KEY`, and optionally the `LANGFUSE_*` values.
2. Settings, Pages: set **Source** to **GitHub Actions**.
3. Actions tab: run **daily** once. After that it runs every morning at 06:00 IST.

`docs/` is a plain static site, so it can also be served by Vercel or any static host.

## Documents

[Problem statement](problem_statement.md) · [Constitution](constitution.md) · [Spec](specs/001-daily-brief.md) ·
[Decisions](DECISIONS.md) · [Handoff: what is verified](HANDOFF.md)
