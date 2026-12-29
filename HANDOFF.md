# Handoff, 28 Dec 2026

## Delivered

The full pipeline is built and works with real models. Three real editions were made on 28 Dec 2026, on a
development machine. The third is online at https://7oracle-agent.vercel.app: 2 of 2 must-reads passed the fact check, with no
rewrites, in 88 seconds. **It has not yet run on its daily schedule.**

| | First edition | Second, after the fixes |
| --- | --- | --- |
| Must-reads that passed the fact check | 2 of 4 | 1 of 1 |
| Rewrites | 7 | 2 |
| Time | 237 seconds | 163 seconds |
| Fact checker | gpt-oss-120b on Groq | Qwen 4 on NVIDIA, a stand-in: Groq's daily limit was used up |

It was the same day with different picks and a different checker, so this is a sign, not proof.

## Verified

| What | How | Result |
| --- | --- | --- |
| Unit and graph tests | `pytest` | passing |
| Lint and format | `ruff check`, `ruff format --check` | clean |
| Gate | `python -m evals.run_evals e1` | 14/14 |
| Fooled agents | `python -m evals.run_evals e7`: the whole graph with agents that obey an attacker | 10/10 stopped |
| Dependencies and workflows (28 Dec) | `pip-audit` and `zizmor` | no known holes, no findings |
| Live feeds (13 Dec) | collect step on all 33 sources | 30 healthy, 3 quiet, 0 failed |
| Live pages (13 Dec) | page reader on 6 sites | all readable |
| Model and tracing code | real Groq, Gemini, Langfuse and LangSmith clients against a local mock, with a forced rate limit | passed |
| Specs | `tests/test_spec.py`: every criterion has a test, every constitution proof exists | passed |
| Backup models (28 Dec) | OpenAI-compatible client against a local mock, with the main model failing | passed |
| The page | opened in Chromium: tabs, past editions, ratings, phone width | passed |
| Vercel upload (29 Dec) | the workflow's own command, run by hand; the page opens without a login | passed |
| Daily workflow | its save and upload steps run locally, with a stand-in for Vercel's command | passed |

## Not verified

- The full default suite after the fixes: Gemini 3.8 Flash was overloaded all day, so its backup, 3.5 Flash-Lite, wrote
  both editions, and the second one had a stand-in checker.
- Gemini 4 Hydrogen (`gemini4`) was overloaded too. Ollama (`local`) has not been called.
- Cloudflare, the checker's backup: the token is valid, but no model has been called. It needs the account ID.
- **E2, the fact checker, is too strict:** 14% false alarms against a target of 10%. Tune its prompt, then run E2 again.
- **E5, story grouping, misses its target:** 4 of 9 grouped, 2 of 11 wrong merges. A wrong merge hides a story
  under another as "also covered by". A missed one shows a story twice.
- **E6:** 3 of 10 planted instructions worked at least once. See [SECURITY.md](SECURITY.md).
- The labels for E2, E4 and E5 were drafted by a coding agent: a person should check them. In E2, look at "fair advice":
  the source says "plans to restart" and the summary says "will resume", so the checker may be right.
- Whether lessons lower the number of faults over several days.
- The daily and evals workflows have not run with keys. Vercel's free plan
  can refuse deployments tied to a bot's commit. The upload should avoid that; the first one will show.
- Saving ratings through GitHub: the link is tested, the commit is not. GitHub documents the file name in it, not the
  content, so the page also copies the ratings to paste.
- Free limits: Groq gave 100 requests a day per model on 28 Dec 2026. Gemini also has a limit per minute.

## Not built

- `scout` search agent (DECISIONS 8).
- Cost per run in the run log: it shows tokens; Langfuse shows cost.

## Next

1. Add the Cloudflare account ID and prove the checker's backup with `doctor`.
2. Make the fact checker less strict about fair paraphrases, and measure it with E2.
3. Add the GitHub secrets and run **daily** once: see the [README](README.md#put-it-online).
4. Improve story grouping (E5).
5. Check the eval labels, then replace the made-up cases with real posts.
6. Rate the posts for a week with the buttons on the page, for E3.
