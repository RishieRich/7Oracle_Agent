# Handoff, 28 Dec 2026

## Delivered

The full pipeline is built. Offline it runs end to end and publishes the page. The code-only layer also
works on the live web. **No real model call has been made yet.**

## Verified

| What | How | Result |
| --- | --- | --- |
| Unit and graph tests | `pytest` | passing |
| Lint and format | `ruff check`, `ruff format --check` | clean |
| Gate | `python -m evals.run_evals e1` | 13/13 |
| Live feeds (13 Dec) | collect step on all 33 sources | 30 healthy, 3 quiet, 0 failed |
| Live pages (13 Dec) | page reader on 6 sites | all readable |
| Model and tracing code | real Groq, Gemini, Langfuse and LangSmith clients against a local mock, with a forced rate limit | passed |
| Specs | `tests/test_spec.py`: every criterion has a test, every constitution proof exists | passed |
| Backup models (28 Dec) | OpenAI-compatible client against a local mock, with the main model failing | passed |
| The page | opened in Chromium: tabs, past editions, ratings, phone width | passed |
| Daily workflow | its save and upload steps run locally, with a stand-in for Vercel's command | passed |

## Not verified

- Model IDs were checked against the providers' docs, not against a real account. Run `doctor` first.
- Hugging Face, NVIDIA and Ollama have not been called for real, so the `local` and `nvidia` suites are unproven.
- The checker's rule for advice is new and untuned. Watch for false alarms in E2.
- Whether lessons lower the number of faults with a real model, and whether the checker names the right kind of fault.
- Whether the ranker groups stories well: E5 is written but needs keys.
- Writing quality, ranking quality and the prompts are untuned. E2, E3 and E5 have not been run.
- The daily and evals workflows have not run with keys, and nothing has been uploaded to Vercel yet. Vercel's free plan
  can refuse deployments tied to a bot's commit. The upload should avoid that; the first one will show.
- Saving ratings through GitHub: the link is tested, the commit is not. GitHub documents the file name in it, not the
  content, so the page also copies the ratings to paste.
- Free-tier daily limits: check your own account pages. Published figures for Groq disagree.

## Not built

- `scout` search agent (DECISIONS 8).
- E4 why-quality eval: needs ratings of the "why it matters" lines.
- Cost per run in the run log: it shows tokens; Langfuse shows cost.

## Next

1. Add the two API keys to `.env`, run `doctor`, then `run`.
2. Put it online: the steps are in the [README](README.md#put-it-online).
3. Read the trace of each step, note what went wrong and where, and fix the most common fault first.
4. Replace the synthetic E2 cases with real posts.
5. Rate the posts for a week with the buttons on the page, for E3.
