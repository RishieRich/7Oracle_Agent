# Spec 006: the live site

Rules: [constitution.md](../constitution.md).

## Problem

The brief needs a public address that people can open and share.

## Design

GitHub Actions runs the agents. Vercel only serves the finished pages.

```mermaid
flowchart LR
  subgraph actions ["GitHub Actions, every morning"]
    run["python -m brief run"] --> commit["commit the page,<br/>data and memory"]
  end
  commit -- "upload docs/" --> vercel["Vercel<br/>public site"]
  vercel --> reader((reader))
```

Why not run the agents on Vercel? A run waits on free-tier rate limits and can outlast the 5 minutes a free
function gets, and memory needs a disk that stays. A visitor also never triggers a model call, so traffic
costs nothing and cannot use up the quota.

| Secret (GitHub, Actions) | For |
| --- | --- |
| `GEMINI_API_KEY`, `GROQ_API_KEY` | the agents |
| `VERCEL_TOKEN`, `VERCEL_ORG_ID`, `VERCEL_PROJECT_ID` | the upload |

## What must never happen

- A key reaches Vercel or the page.
- A failed upload loses an edition. The edition is committed first.

## Acceptance criteria

| ID | Criterion |
| --- | --- |
| L1 | After saving the edition, the daily run uploads `docs/` and nothing else |
| L2 | Without the Vercel secrets the upload is skipped with a notice, and the run still succeeds |
| L3 | Only the upload step can read the Vercel token, and it cannot read the model keys |
| L4 | Every page carries a title and description for link previews, and its own icon |
| L5 | No key is written into a published page |

## Not included

Accounts, a custom domain, and running the brief on demand for visitors.
