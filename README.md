# 7Oracle Agent: Frontier Brief

[![ci](https://github.com/RishieRich/7Oracle_Agent/actions/workflows/ci.yml/badge.svg)](https://github.com/RishieRich/7Oracle_Agent/actions/workflows/ci.yml)

**A daily AI newsletter that writes, fact-checks and publishes itself, built to run on free model tiers.**

It reads 33 sources, picks up to five posts worth your time, and says why each one matters to you. A model
from a different family checks what was written. If the edition breaks a rule, yesterday's page stays up.

![The page, built from sample posts](assets/brief.png)

*Offline sample edition. Built with LangGraph, LangChain, and Langfuse or LangSmith.*

## How it works

```mermaid
flowchart TD
  collect[collect] --> rank([rank])
  rank -- "one per must-read" --> load
  subgraph review ["review, in parallel"]
    load[load] --> write([write]) --> check([check])
    check -. "failed, max 2" .-> write
    check --> finish[finish]
  end
  finish --> edit([edit]) --> proof([proof])
  proof -. "failed, max 2" .-> edit
  proof --> gate{gate}
  gate -- pass --> publish[publish]
  gate -- fail --> keep["keep yesterday's page"]

  classDef agent fill:#ede7f6,stroke:#5e35b1,color:#1f1147
  classDef code fill:#fff3e0,stroke:#ef6c00,color:#3e2000
  class rank,write,check,edit,proof agent
  class collect,load,finish,gate,publish,keep code
```

Purple steps ask a model. Orange steps are plain code. **Code owns the facts, agents own the judgment.**

| Agent | Job | Sees only | Default model |
| --- | --- | --- | --- |
| rank | choose the must-reads, one per story | one line per post | gpt-oss-20b on Groq |
| write | blurb, and why it matters | one post | Gemini Flash |
| check, proof | find unsupported claims | the source and the text | gpt-oss-120b on Groq |
| edit | summary and one thing to try | the finished items | Gemini Flash |

## Try it in a minute, no keys

You need Python 3.11+ and [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/RishieRich/7Oracle_Agent
cd 7Oracle_Agent
uv sync
uv run python -m brief run --offline
```

This runs the whole graph on sample posts with stand-in models. Open `build/offline/docs/index.html`.

## The engineering ideas

| Idea | What it means here | Where |
| --- | --- | --- |
| Context engineering | each agent gets the smallest slice it needs, within a token budget | `agents/`, `config/pipeline.yaml` |
| State management | typed graph state, a private state per must-read, a checkpoint after every step | `state.py`, `runner.py` |
| Memory | it remembers stories, not only links, so old news does not return from another site | `memory.py` |
| Bounded loops | a failed draft goes back with the exact problem, twice at most | `graph.py` |
| Guardrails | agents return IDs, never links; code checks every number; the gate fails closed | `nodes/gate.py` |
| Evals | planted defects for the gate, planted errors for the checker | `evals/` |
| Observability | one trace per run, one span per step | `tracing.py` |

Paths without a folder are in `src/brief/`. `graph.py` is the best place to start reading.

### State and memory

```mermaid
flowchart LR
  profile["Reader profile<br/>config/reader.yaml"] --> run
  picks[("Recent stories<br/>memory.sqlite")] --> run
  run["Run state<br/>one run"] --> item["Item state<br/>one must-read"]
  item --> run
  run -- "after every step" --> cp[("Checkpoints<br/>resume a stopped run")]
  run -- "after publishing" --> picks
```

## How it is built

**Spec, then a failing test, then code.** Each criterion in [specs/](specs/) has an ID, and a test claims it:

```python
@pytest.mark.spec("B6")  # "A draft that breaks a gate rule keeps the previous page and is logged"
def test_a_failed_gate_keeps_the_previous_page(offline, monkeypatch):
```

The build fails if a criterion has no test, or if a rule in the [constitution](constitution.md) names a
proof that does not exist.

## Real run

1. Copy `.env.example` to `.env`. Add `GEMINI_API_KEY` and `GROQ_API_KEY`; both have free tiers.
2. `uv run python -m brief doctor` proves the keys and model IDs work.
3. `uv run python -m brief run` writes `docs/index.html`.

If a run stops part way, it prints a `--resume` command that continues from the last step.
To see traces, add the `LANGFUSE_*` or `LANGSMITH_*` values to `.env`.

## Make it yours

| To change | Edit |
| --- | --- |
| Who it is for | `config/reader.yaml` |
| Models | `BRIEF_MODELS`, and the files in `config/models/` |
| Window, budgets, retries | `config/pipeline.yaml` |
| How an agent writes | its `prompt.md` |
| Sources | `uv run python -m brief add-source --id x --name "X" --group others --site https://... --feed https://...` |

### Model suites

A suite names one model per role. Set `BRIEF_MODELS` in `.env` to switch.

| Suite | Runs on | Cost |
| --- | --- | --- |
| `free` (default) | Gemini and Groq | free tiers |
| `nvidia` | Nemotron on NVIDIA, checked by Groq | see your NVIDIA account |
| `local` | Ollama on your own machine | none, and no keys |

To add one, copy a file in `config/models/`. Hugging Face is wired in too. The tests hold every
suite to the same rules, such as "the checker is never from the writer's family". Then `doctor` proves the
models answer, and `uv run python -m evals.run_evals e2` shows whether the checker is good enough.

## Run it every morning

1. Settings, Secrets and variables, Actions: add `GEMINI_API_KEY` and `GROQ_API_KEY`.
2. Settings, Pages: set **Source** to **GitHub Actions**.
3. Actions tab: run **daily** once. After that it is scheduled for 06:00 IST.

Every edition keeps its own page, such as `2026-12-28.html`, listed under **Past editions**.

Posts have **Useful** and **Not useful** buttons. The saved ratings test how well the ranker picks (E3).

## Status

Tests, gate evals and the offline run pass. Real models have not been run yet, so writing and ranking
quality are not measured. [HANDOFF.md](HANDOFF.md) lists what is verified and what is not.

## Documents

[Problem statement](problem_statement.md) · [Constitution](constitution.md) · [Specs](specs/) ·
[Decisions](DECISIONS.md) · [Handoff](HANDOFF.md)
