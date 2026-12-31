# Spec 009: behind the scenes

Rules: [constitution.md](../constitution.md).

## Problem

The page shows the result, not the work. A visitor cannot see that several agents made it, that a draft was sent back,
or why. "Checked by a second model" has to be taken on trust.

## Design

A tab on every edition draws the path that edition really took, from agent to agent.

```mermaid
flowchart LR
  steps["each step leaves<br/>a count or a kind of fault"] --> file["the edition's data"]
  file --> map["the page draws the path<br/>and can replay it"]
```

| Shown | Comes from |
| --- | --- |
| Memory: recent stories and lessons in use | `recall` |
| Collector: sources that answered, posts found | `collect` |
| Ranker: posts read, stories picked | `rank` |
| One column per must-read: page read, every draft, every check | `load`, `write`, `check` |
| Editor and its checks | `edit`, `proof` |
| Gate and publish | an edition only exists if it passed |
| The model that answered for each agent | the replies, so a backup is shown when it did the work |

The page derives everything else, such as the number of rewrites. No model writes about its own work: the sentences
are fixed text on the page, filled in with counts.

## What must never happen

- A rejected draft, or the checker's words about it, reaches the page. Only the kind of fault does.
- The page shows a path that the run did not take, or names a model that did not answer.

## Acceptance criteria

| ID | Criterion |
| --- | --- |
| P1 | Every check of every draft is recorded in order, for each must-read and for the editor's text |
| P2 | A story that never passed ends with its last fault, and the page says it shows the source's own words |
| P3 | The edition records what each step before the fan-out handled: stories recalled, posts collected, posts ranked |
| P4 | Each agent is shown with the models that answered for it |
| P5 | No rejected draft and no word of the checker is in the page or its data |
| P6 | The page has plain words for every kind of fault |
| P7 | A past page shows its own path. An edition from before this feature has no tab |

## Not included

A live view while a run is going, times per step, and paths of rejected editions: the run log has their reasons.
