# Spec 002: model suites

Rules: [constitution.md](../constitution.md). The pipeline itself: [spec 001](001-daily-brief.md).

## Problem

Trying other models means editing several settings by hand, and it is easy to break the rule that the
writer and the checker come from different families.

## Design

A suite is one file in `config/models/` that names a model for every role. `BRIEF_MODELS` picks the suite,
from `.env` or the shell. Python knows providers, never models.

| Suite | For | Needs |
| --- | --- | --- |
| `free` | the daily run, and the default | Gemini and Groq keys |
| `gemini4` | the default with Gemini 4 Hydrogen as the writer | the same keys |
| `nvidia` | trying Nemotron as the writer | NVIDIA and Groq keys |
| `local` | private or offline work on your own machine | Ollama with the models pulled |

To add a suite, add a file. The tests pick it up and hold it to the same rules.

## Acceptance criteria

| ID | Criterion |
| --- | --- |
| M1 | `BRIEF_MODELS` picks the suite; without it the suite is `free` |
| M2 | An unknown suite stops the run and lists the valid ones |
| M3 | In every suite, no checker shares a model family with any writer, backups included |
| M4 | Every suite fills every role, using providers the code knows |
| M5 | Only main models need a key; a backup without one is ignored |
| M6 | A backup answers when the main model fails, without a long wait |
| M7 | No model ID is written in Python |
| M8 | The run log names the suite, so results can be compared |
| M9 | `doctor` fails a model that cannot return structured output |

## How to compare suites

Run `doctor`, then `python -m evals.run_evals e2`, once per suite. A checker that misses the E2 target does
not become the default.

## Not included

Choosing a model automatically, and mixing suites within a run.
