# 7Oracle Agent: Frontier Brief

[![ci](https://github.com/RishieRich/7Oracle_Agent/actions/workflows/ci.yml/badge.svg)](https://github.com/RishieRich/7Oracle_Agent/actions/workflows/ci.yml)

**A daily AI newsletter that writes, fact-checks and publishes itself, built to run on free model tiers.**

Every morning it reads 33 sources, picks up to five posts worth your time, and says why each one matters.
A second model, from a different family, checks the writing. If an edition breaks a rule, the last good
page stays up.

![The page, built from sample posts](assets/brief.png)

*A sample edition. Built with LangGraph and LangChain, on Gemini and Groq.*

## Try it in a minute, no keys

You need Python 3.11+ and [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/RishieRich/7Oracle_Agent
cd 7Oracle_Agent
uv sync
uv run python -m brief run --offline
```

This runs the whole graph on sample posts with stand-in models. Open `build/offline/docs/index.html`.

## How it works

```mermaid
flowchart TD
  recall[recall] --> collect[collect] --> rank([rank])
  rank -- "one per must-read" --> load
  rank -. "nothing new" .-> edit
  subgraph review ["review, in parallel"]
    load[load] --> write([write]) --> check([check])
    check -. "failed, max 2" .-> write
    check --> finish[finish]
  end
  finish --> edit([edit]) --> proof([proof])
  proof -. "failed, max 2" .-> edit
  proof --> gate{gate}
  gate -- pass --> publish[publish] --> learn[learn]
  gate -- fail --> keep_previous["keep the last good page"] --> learn
  learn -. "memory, next morning" .-> recall

  classDef agent fill:#ede7f6,stroke:#5e35b1,color:#1f1147
  classDef code fill:#fff3e0,stroke:#ef6c00,color:#3e2000
  class rank,write,check,edit,proof agent
  class recall,collect,load,finish,gate,publish,keep_previous,learn code
```

Purple steps ask a model. Orange steps are plain code. **Code owns the facts, agents own the judgment.**

| Agent | Job | Sees only | Default model |
| --- | --- | --- | --- |
| rank | choose the must-reads, one per story | one line per post | gpt-oss-20b on Groq |
| write | a short summary, and why it matters | one post | Gemini Flash |
| check, proof | find claims the source does not support | the source and the text | gpt-oss-120b on Groq |
| edit | the day's summary and one thing to try | the finished items | Gemini Flash |

## The engineering ideas

The models are rented. The **harness** around them is what this project builds: what each agent sees, who
checks it, what it remembers and when it stops. [HARNESS.md](HARNESS.md) explains it, with a proof for each claim.

| Idea | What it means here | Where |
| --- | --- | --- |
| Harness | guides before an agent acts, checks after; code first, then a second model | [HARNESS.md](HARNESS.md) |
| Loops | a failed draft goes back with the exact problem, twice at most; a run has a call budget | `graph.py`, `llm.py` |
| Learning | a fault that keeps coming back puts a lesson in the writer's prompt, until it stops | `nodes/memory.py`, `config/lessons.yaml` |
| Graph | tests check its shape: nothing is published without the gate, and every loop has a check | `graph.py`, `tests/test_harness.py` |
| Memory | it remembers stories, not only links, so old news does not return from another site | `memory.py` |
| Context | each agent gets the smallest slice it needs, within a token budget | `agents/`, `config/pipeline.yaml` |
| Guardrails | agents return IDs, never links; code checks every number; the gate fails closed | `nodes/gate.py` |
| Observability | one trace per run, one span per step, in Langfuse or LangSmith | `tracing.py` |

Paths without a folder are in `src/brief/`. Start with `graph.py`: it is the whole system on one page.

### Evals

| Eval | Question | Target | Result |
| --- | --- | --- | --- |
| E1 | does the gate catch planted defects? | all 13 | 13 of 13 |
| E2 | does the checker catch false claims? | 90%, with 10% false alarms at most | needs keys |
| E3 | does the reader find the picks useful? | 60%, and better than newest-first | needs keys and ratings |
| E5 | are posts on the same event grouped? | 5 of 6, with no wrong merge | needs keys |

E3 gets its answers from the page: must-reads and radar posts have **Useful** and **Not useful** buttons.

### Spec, then a failing test, then code

Each criterion in [specs/](specs/) has an ID, and a test claims it:

```python
@pytest.mark.spec("B6")  # "A draft that breaks a gate rule keeps the previous page and is logged"
def test_a_failed_gate_keeps_the_previous_page(offline, script):
```

The build fails if a criterion has no test, or if a rule in the [constitution](constitution.md) names a proof
that does not exist.

## Run it for real

1. Copy `.env.example` to `.env`. Add `GEMINI_API_KEY` and `GROQ_API_KEY`; both have free tiers.
2. `uv run python -m brief doctor` proves the keys and models work.
3. `uv run python -m brief run` writes `docs/index.html`.

If a run stops part way, it prints a `--resume` command that continues from the last step.

## Put it online

GitHub Actions runs the agents each morning and Vercel serves the pages. [Why](specs/006-live-site.md#design).

1. Create the Vercel project by uploading the sample edition (needs Node.js):

   ```bash
   uv run python -m brief run --offline
   npx vercel deploy build/offline/docs
   ```

   The project's IDs are now in `build/offline/docs/.vercel/project.json`.
2. In GitHub, open Settings, Secrets and variables, Actions, and add:

   | Secret | From |
   | --- | --- |
   | `GEMINI_API_KEY`, `GROQ_API_KEY` | your `.env` |
   | `VERCEL_TOKEN` | Vercel, Account Settings, Tokens |
   | `VERCEL_ORG_ID`, `VERCEL_PROJECT_ID` | `orgId` and `projectId` in that file |

3. In the Actions tab, run **daily** once. After that it is scheduled for 06:00 IST.

Every edition keeps its own page, such as `/2026-12-28.html`, listed under **Past editions**.

## Make it yours

| To change | Edit |
| --- | --- |
| Who it is for | `config/reader.yaml` |
| Sources | `uv run python -m brief add-source --id x --name "X" --group others --site https://... --feed https://...` |
| Window, budgets, retries | `config/pipeline.yaml` |
| How an agent writes | its `prompt.md`, and `config/lessons.yaml` |
| Models | set `BRIEF_MODELS` to a suite in `config/models/` |

| Suite | Runs on | Cost |
| --- | --- | --- |
| `free` (default) | Gemini and Groq | free tiers |
| `nvidia` | Nemotron on NVIDIA, checked by Groq | see your NVIDIA account |
| `local` | Ollama on your own machine | none, and no keys |

Tests hold every suite to the same rules, such as "the checker is never from the writer's family".

## Status

Tests, the gate eval and the offline run pass. No real model has been called yet, so writing and ranking
quality are not measured. [HANDOFF.md](HANDOFF.md) lists what is verified and what is not.

**Read more:** [Harness](HARNESS.md) · [Problem statement](problem_statement.md) · [Constitution](constitution.md) · [Specs](specs/) ·
[Decisions](DECISIONS.md) · [Handoff](HANDOFF.md)
