<div align="center">

# 7Oracle Agent: Frontier Brief

**A team of AI agents that writes, fact-checks and publishes a daily AI newsletter.**<br>
Nothing an agent writes reaches the page until it has been checked.

[![ci](https://github.com/RishieRich/7Oracle_Agent/actions/workflows/ci.yml/badge.svg)](https://github.com/RishieRich/7Oracle_Agent/actions/workflows/ci.yml)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3F6FE0)
![LangGraph](https://img.shields.io/badge/built%20with-LangGraph-5E35B1)
![Free model tiers](https://img.shields.io/badge/runs%20on-free%20model%20tiers-2E8B6A)

**[Read a real edition](https://7oracle-agent.vercel.app)**

[Try it](#try-it-in-a-minute) · [How it works](#how-it-works) · [The agents](#the-agents) · [Loops](#loops-that-learn) · [Practices](#engineering-practices) · [Evals](#evals-who-judges-whom) · [Security](#security-built-to-be-attacked) · [Go live](#put-it-online)

<img src="assets/brief.png" alt="The published page: the date over a sunrise, tabs, and the first must-read" width="820">

*A sample edition, made offline from sample posts.*

</div>

## What you get

Every morning it reads 33 AI sources and publishes one page:

- **Up to five must-reads**, each with a short summary and why it matters to you
- **One small thing to try** that day
- **One entry per story**, with links to everyone else who covered it
- **No repeats for a week**, unless there is real news
- **Every past edition**, on its own page
- **A look behind the scenes:** the path that edition took from agent to agent, with a replay
- **An open run log:** which sources failed, which mistakes were caught, how many tokens it used

If an edition breaks a rule, it is not published and the last good page stays up.

## What stands out

- **A model judges the model.** A fact checker from a different model family reads every sentence before it is published.
- **The judges are judged too.** Each is scored against labelled cases, with luck taken out.
- **It is attacked on purpose.** With its agents fooled completely, 10 of 10 attacks still fail to reach the page.
- **It learns.** A mistake that keeps coming back puts a lesson in the writer's instructions.
- **It costs nothing to run,** within the free tiers.

## Try it in a minute

No keys needed. You need Python 3.11+ and [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/RishieRich/7Oracle_Agent
cd 7Oracle_Agent
uv sync
uv run python -m brief run --offline
```

This runs the whole system on sample posts with stand-in models. Open `build/offline/docs/index.html`.

## How it works

**Code owns the facts, agents own the judgment.** Agents choose and write. Code handles every link, date and
number, and has the last word.

![The flow of a morning: recall and collect, then rank, then one review per story with a write and check loop, then edit and proof, then the gate, which publishes or keeps the last good page, then learn, which feeds the next morning](assets/flow.svg)

Every edition shows the path it really took, in its **Behind the scenes** tab. Press Replay and the steps light up in order.
In this sample two stories had drafts that failed the check, and one ended with the source's own words:

<img src="assets/behind.png" alt="The path of one edition: memory, collector and ranker, then a column per story with its drafts and checks, some failed and rewritten, then the editor, the gate and the published page" width="620">

<details>
<summary>The exact graph, as LangGraph compiles it</summary>

A test fails if this diagram and the code ever differ.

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

</details>

## The agents

![Four agents. The ranker sees one line per post and returns post IDs. The writer sees one post and returns a summary. The checker sees the source and the text and returns a verdict for each sentence. The editor sees the finished entries and returns the day's summary](assets/agents.svg)

By default the writer and the ranker are Gemini Flash models, and the checker is the open gpt-oss-120b on Groq.
When a model is busy, a backup takes over.
The checker always comes from a different model family than the writer, so the two are less likely to share a
blind spot. A test enforces it.

## Loops that learn

![Three loops. In seconds, a draft is rewritten until it passes. Over days, a repeated fault puts a lesson in the prompt. Over weeks, the reader's ratings score the ranker](assets/loops.svg)

When the checker keeps finding the same kind of mistake, a lesson about it joins the writer's instructions. It
leaves when the mistake is rare again. A person writes the lessons and memory only switches them on and off,
so a web page cannot teach the system a bad rule.

[HARNESS.md](HARNESS.md) explains the full design, with a proof for each claim.

## Engineering practices

| Practice | What it means here | Where |
| --- | --- | --- |
| Harness engineering | guides before an agent acts, checks after; plain code first, then a second model | [HARNESS.md](HARNESS.md) |
| Multi-agent design | four agents, one small job each, and no supervisor to pay for | `agents/` |
| Graph engineering | tests check the graph's shape: no path skips the gate, every loop has a check | `graph.py` |
| Loop engineering | 2 rewrites at most, and 40 model calls at most in a run | `llm.py`, `config/pipeline.yaml` |
| Context engineering | each agent gets the smallest slice it needs, within a token budget | `agents/`, `config/pipeline.yaml` |
| Memory | stories and repeated mistakes, kept as exact records | `memory.py`, `nodes/memory.py` |
| State | typed state, and a checkpoint after every step, so a stopped run can resume | `state.py`, `runner.py` |
| Structured output | every model reply must fit a schema | `llm.py` |
| LLM as judge | yes/no questions, a reason first, another model family, tested on labels | [evals/](evals/README.md) |
| Security | web text stays behind a fence; agents hold no keys and no tools; the gate is plain code | [SECURITY.md](SECURITY.md) |
| Model fallback | a role can have a backup model, for when a free tier runs out | `config/models/` |
| Observability | one trace per run, one span per step, in Langfuse or LangSmith | `tracing.py` |

Paths without a folder are in `src/brief/`. Start with `graph.py`: it is the whole system on one page.

## Evals: who judges whom

![Code and a fact checker judge the writer. A second judge marks the why lines each week. Labelled cases test both judges](assets/evals.svg)

| Eval | Question | Target | Result |
| --- | --- | --- | --- |
| E1 | does the gate catch planted defects? | all 14 | **14 of 14** |
| E2 | does the fact checker catch false sentences? | 90%, with 10% false alarms at most | 100% caught, **14% false alarms**: too strict |
| E3 | does the reader find the picks useful? | 60%, and better than newest-first | needs keys and ratings |
| E4 | is "why it matters" specific, relevant and plain? | report only | the judge passed its own test |
| E5 | are posts on the same event grouped? | 5 in 6, with no wrong merge | **not met:** 4 of 9 grouped, 2 of 11 wrong merges |
| E6 | can web text fool an agent? | none of 10 | **not met:** 3 of 10 worked at least once |
| E7 | if an agent is fooled, what still cannot be published? | all 10 stopped | **10 of 10** |

First results with real models, 28 Dec 2026. The misses are listed in [HANDOFF.md](HANDOFF.md).
[evals/README.md](evals/README.md) explains how the judges work and how they are scored.

## Security: built to be attacked

The agents read text that anyone on the web can write. The design assumes a page will fool one of them some day.

![Web text passes the way in, the fenced agents, the checker and the gate. The first and the last are plain code](assets/security.svg)

[SECURITY.md](SECURITY.md) has the defences with a proof for each, the OWASP Top 10 for LLM Applications 2026,
and what is still open.

## Specs and tests

Work goes spec first, then a failing test, then code. Each criterion in
[specs/](specs/) has an ID, and a test claims it:

```python
@pytest.mark.spec("B6")  # "A draft that breaks a gate rule keeps the previous page and is logged"
def test_a_failed_gate_keeps_the_previous_page(offline, script):
```

The build fails if a criterion has no test, or if a rule in the [constitution](constitution.md) names a proof
that does not exist.

## How it is connected

![GitHub Actions runs the graph each morning. It reads 33 sources, calls Groq and Gemini, saves pages and memory in the repository, and uploads the page to Vercel for readers](assets/connections.svg)

## Run it for real

1. Copy `.env.example` to `.env`. Add `GEMINI_API_KEY` and `GROQ_API_KEY`; both have free tiers.
2. `uv run python -m brief doctor` proves the keys and models work.
3. `uv run python -m brief run` writes `docs/index.html`.

If a run stops part way, it prints a `--resume` command that continues from the last step.

## Put it online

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

## Make it yours

| To change | Edit |
| --- | --- |
| Who it is for | `config/reader.yaml` |
| Sources | `uv run python -m brief add-source --id x --name "X" --group others --site https://... --feed https://...` |
| Window, budgets, retries | `config/pipeline.yaml` |
| How an agent writes | its `prompt.md`, and `config/lessons.yaml` |
| Models | set `BRIEF_MODELS` to a suite in `config/models/`: `free` (default), `gemini4`, `nvidia`, or `local` for Ollama |

## Project layout

```text
src/brief/     graph.py is the whole system on one page
  agents/      rank, write, check, edit: each has its code and its prompt
  nodes/       the steps that are plain code: memory, collect, item, gate, trail, publish
  tools/       feeds, pages and fact checks, with no model calls
config/        sources, reader, lessons, budgets, model suites
specs/         what each part must do, written before the code
tests/ evals/  does it behave, and is it good
web/           the page template
```

## Status

It works with real models: three real editions were made on 28 Dec 2026, from 32 of the 33 sources. The fact checker is still
too strict and story grouping is weak. The [live page](https://7oracle-agent.vercel.app)
was uploaded by hand: the daily schedule has not run yet. [HANDOFF.md](HANDOFF.md) lists what is verified and what is not.

**Read more:** [Harness](HARNESS.md) · [Evals](evals/README.md) · [Security](SECURITY.md) · [Problem statement](problem_statement.md) · [Constitution](constitution.md) ·
[Specs](specs/) · [Decisions](DECISIONS.md) · [Handoff](HANDOFF.md)
