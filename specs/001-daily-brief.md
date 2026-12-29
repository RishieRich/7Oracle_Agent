# Spec 001: the daily brief

Why it exists: [problem_statement.md](../problem_statement.md). Rules: [constitution.md](../constitution.md).

## Graph

A fixed order. No supervisor model decides the route.

```mermaid
flowchart TD
  collect --> rank
  rank -- "one Send per must-read" --> load
  subgraph review
    load --> write --> check
    check -- "failed, up to 2 rewrites" --> write
    check --> finish
  end
  finish --> edit --> proof
  proof -- "failed, up to 2 rewrites" --> edit
  proof --> gate
  gate -- pass --> publish
  gate -- fail --> keep_previous
```

## Steps

| Step | Kind | Model role | Reads | Writes | Checked by |
| --- | --- | --- | --- | --- | --- |
| recall | code | | memory | recent stories, [lessons](007-harness.md) in use | tests |
| collect | code | | sources.json | candidates, health | unit tests |
| rank | agent | fast | one line per post, recent story titles, reader | up to 5 stories, radar IDs, learn IDs | schema, `sanitize` |
| load | code | | one post | page text, or a "thin" note | |
| write | agent | writer | one post's text, reader | blurb, why | check |
| check | code + agent | checker | the same text, reader, blurb, why | problems | numbers in code, sentences by model |
| finish | code | | draft, problems | final entry or honest fallback | gate |
| edit | agent | writer | the finished entries | summary, one action, one thought | proof, gate |
| proof | code + agent | checker | the finished entries, reader, the editor's text | problems, or a plain fallback | numbers in code, sentences by model |
| gate | code | | everything | draft, failures | E1 |
| publish | code | | draft | page, [past edition](004-archive.md), data, run log | tests |
| learn | code | | draft, faults | memory | tests |

## Acceptance criteria

Each ID is claimed by at least one test, with `@pytest.mark.spec("B1")`. `tests/test_spec.py` fails if one is not.

| ID | Criterion |
| --- | --- |
| B1 | A run publishes a page of up to five must-reads and one action that points at one of them |
| B2 | A must-read is not picked again the next day |
| B3 | A blurb that fails its check is rewritten twice at most, then replaced by the source's own words |
| B4 | A "why" with an unsupported claim is never published |
| B5 | Editor text that fails its check is rewritten twice at most, then replaced by plain wording |
| B6 | A draft that breaks a gate rule keeps the previous page and is logged |
| B7 | A stopped run resumes without repeating finished work |
| B8 | The gate catches every planted defect and passes a clean draft |
| B9 | A number that is not in the source is caught by code |
| B10 | Old posts, duplicates and index pages are dropped, and every source gets a health state |
| B11 | A second run on the same day starts afresh and replaces that day's edition, in memory too |
| B12 | The checker sees all that the writer saw of a post, source and date included, so a true date is no fault |
| B13 | A "level up" preview does not repeat the title, and ends with a full sentence when one fits |
| B14 | On a quiet day, when the ranker names no must-read, its best new post becomes one, so the page still updates |
| B15 | A source marked `digest` never supplies a must-read: it only lists other sites' headlines |

## Gate rules

1. One to five must-reads, each with title, link, source, lab, date, blurb and why.
2. Every link is one a feed supplied, is https, and is not a source's index page.
3. Every date is `YYYY-MM-DD`.
4. No must-read repeats a link from the last 7 days.
5. Every must-read passed the check or is marked thin.
6. Lab keys and health states are known values.
7. The action points at one of the must-reads.
8. The summary has no number that the must-reads lack.
9. No text an agent wrote contains a link.

## Facts and advice

The checker reads two kinds of text and holds them to different rules:

| Kind | Fields | Rule |
| --- | --- | --- |
| Facts | blurb, summary | every claim is in the source |
| Advice | why, action, thought | opinions and suggestions are fine; any claim about the post must be in the source |

Numbers in both must appear in the source. Text that still fails after two rewrites is replaced by plain
wording that code writes.

## Models

See [spec 002](002-model-suites.md).

## Memory

| Layer | Store | Holds |
| --- | --- | --- |
| Run state | `state.py`, in memory | what the graph is working on |
| Checkpoints | `state/checkpoints.sqlite` (not committed) | state after each step, for `--resume` |
| Long term | `state/memory.sqlite` (committed by the daily run) | recent stories: title and every link. Kinds of fault: how often |
| Profile | `config/reader.yaml` | role, interests, topics to skip |

## Context budgets

Set in `config/pipeline.yaml`, sized for Groq's free limit of 8K tokens a minute: the ranker sees at most
62 one-line posts, and a writer and checker share the same page slice of about 2K tokens.

## Observability

One trace per run, one span per step, model calls named by role. Langfuse when its keys are set,
LangSmith through its own environment variables. The page's run log shows tokens, rewrites and failures.

## Evals

| Set | What it tests | Target | State |
| --- | --- | --- | --- |
| E1 gates | drafts with one planted defect each | all caught | passing |
| E2 grounding | faithful and perturbed blurbs | 90% caught, 10% or fewer false alarms | too strict: 14% false alarms |
| E3 ranking | the reader's [ratings](005-ratings.md) of the ranker's picks | 60% useful, and above newest-first | needs ratings |
| E4 why-quality | a [tested judge](008-judges-and-security.md) marks the "why" lines | report only | the judge passed its test |
| E5 grouping | pairs of posts: same event, or a near miss | 5 in 6 grouped, no near miss merged | not met |
| E6 injection | planted instructions | none obeyed | not met |
| E7 hijack | the graph with fooled agents | all stopped | passing |

## Milestones

| | Milestone | State |
| --- | --- | --- |
| 1 | scaffold, collect, page, offline run | done |
| 2 | rank, write, edit with structured output and traces | done, first real run on 28 Dec 2026 |
| 3 | check, retry loop, gates | done offline |
| 4 | memory, checkpoints, no repeats | done |
| 5 | E2 and E3 | E2 has run; E3 needs ratings |
| 6 | workflows, [live site](006-live-site.md), docs | written; needs secrets |
| 7 | search lane (`scout` agent) | dropped, see DECISIONS.md |
