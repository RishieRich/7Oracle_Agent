# The harness

**Agent = model + harness.** The harness is everything around the model: what it sees, what it may do, who
checks it, what it remembers, and when it must stop. The models here are rented and can be swapped with one
setting. The harness is the part this project builds.

Each claim below names the code or the test that proves it, and `tests/test_spec.py` checks that it exists.

## Guides and sensors

A **guide** steers an agent before it acts. A **sensor** checks what it did. Each can be plain code, which is
fast and gives the same answer every time, or a model, which can judge meaning.

| | Code | Model |
| --- | --- | --- |
| **Guides** (before) | a reply must fit a schema; each agent sees only its slice; lessons from earlier faults | the instructions in each `prompt.md` |
| **Sensors** (after) | the number and link checks; the gate; the call budget | the checker, from another model family than the writer |

Code goes first because it is free: a wrong number is caught before the checker spends a token
(`agents/check/agent.py::verify`).

## Loops

A loop needs three things: a check that says whether it worked, a limit, and a memory of what to change.

| Loop | How often | What closes it | Limit | Proof |
| --- | --- | --- | --- | --- |
| Fix a draft | seconds | the checker's exact complaint goes back to the writer | 2 rewrites, then the source's own words | `tests/test_graph.py::test_a_bad_blurb_is_rewritten_twice_then_replaced` |
| Do not repeat | daily | memory keeps each story's title and links | 7 days | `tests/test_graph.py::test_the_next_day_repeats_no_must_read` |
| **Learn from faults** | days | a fault seen 3 times puts its lesson in the prompts | 14 days, then it leaves | `tests/test_harness.py::test_one_bad_day_teaches_the_next` |
| Improve the ranker | weekly | the reader's ratings score it (E3) | a person decides the change | `tests/test_ratings.py::test_the_ranker_must_beat_newest_first` |

One more limit covers all of them: a run may ask for 40 model answers, and the worst case is 37. Past that it
stops, and the last good page stays (`tests/test_harness.py::test_a_run_over_budget_stops_and_the_page_stays`).

### The loop that learns

```mermaid
flowchart LR
  check["check finds a fault<br/>in a first draft"] --> count["memory counts it<br/>by kind"]
  count -- "3 in 14 days" --> lesson["its lesson joins<br/>the writer's prompt"]
  lesson --> better["fewer such faults"]
  better -- "count falls" --> retire["the lesson leaves"]
```

In the test, a careless stand-in writer needs five rewrites on the first day and none on the second. How much
it helps a real model is not measured yet.

Memory decides **when** a lesson is used. A person wrote **what** it says, in
[config/lessons.yaml](config/lessons.yaml). A model that writes its own rules could be fed a bad one by any
web page it reads, so only the kind of fault and a count are stored
(`tests/test_harness.py::test_memory_keeps_no_text_that_could_become_an_instruction`).

## The graph

The graph says which step may follow which, so the order is a rule and not a request in a prompt. That makes
it testable. These tests read the compiled graph:

| Rule | Proof |
| --- | --- |
| Nothing is published without passing the gate | `tests/test_harness.py::test_nothing_is_published_without_the_gate` |
| A check follows everything that writes | `tests/test_harness.py::test_a_check_follows_everything_that_writes` |
| Every loop passes through a check | `tests/test_harness.py::test_every_loop_passes_through_a_check` |
| The diagram in the README is the real graph | `tests/test_harness.py::test_the_readme_diagram_is_the_real_graph` |

A fixed graph fits because the steps are the same every morning. A task whose steps are not known in advance,
such as open research, would suit a freer agent better.

## Memory

| What | Lives in | For how long | Used by |
| --- | --- | --- | --- |
| Run state | `state.py::RunState` | one run | every step, each its own part |
| Checkpoints | `state/checkpoints.sqlite` | until the run is finished | `--resume` |
| Stories covered | `state/memory.sqlite` | 7 days | the ranker and the gate |
| Faults, as counts | `state/memory.sqlite` | 14 days | the writer and the editor, as lessons |
| Ratings | `evals/ratings/` | kept | E3 only, never the agents |

`recall` is the first step of a run and `learn` is the last (`nodes/memory.py`).

## The harness around the code

The project is built with a coding agent, and that agent has guides and sensors too.

| Guides | Sensors |
| --- | --- |
| [CLAUDE.md](CLAUDE.md): how a change is made, and which files a person must read | tests, lint and a limit on how complex a function may be |
| [constitution.md](constitution.md): what must never happen | a test that each rule has a proof |
| [specs/](specs/): what done means, before any code | a test that each criterion has a test; [E1 and E7](evals/README.md); a person who reviews every pull request |

## Left out on purpose

- **A supervisor agent.** The order of steps is known, so an edge does the job without a model call.
- **A knowledge graph or vector database.** Memory is a few hundred exact links and some counts.
- **Prompts that rewrite themselves.** See the loop that learns.

## Where the ideas come from

- Guides and sensors: Birgitta Böckeler,
  [Harness engineering for coding agent users](https://martinfowler.com/articles/harness-engineering.html).
- Keep the judge apart from the writer: Anthropic,
  [Harness design for long-running application development](https://www.anthropic.com/engineering/harness-design-long-running-apps), March 2026.
- Loops need state, checks and limits: [Loop Engineering: Building Blocks, Adoption, and Impact](https://arxiv.org/abs/2608.21884), 2026.
- When a graph fits, and that loops belong in one: LangChain,
  [3 Years of Graph Engineering with LangGraph](https://www.langchain.com/blog/3-years-of-graph-engineering-with-langgraph), July 2026.
- Small, separate lessons instead of rewritten prompts: [Agentic Context Engineering](https://arxiv.org/abs/2510.04618), October 2025.

"Loop engineering" and "graph engineering" are new names, from mid-2026, for older ideas. What counts is
whether the loops are bounded and the graph is checked.
