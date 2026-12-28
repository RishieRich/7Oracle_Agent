# Spec 003: one story, one place

Rules: [constitution.md](../constitution.md).

## Problem

Repeats are caught only when the links are identical. If a lab announces something and two blogs cover it,
one story can take three of the five must-reads. It can also return the next day from another site.

## What the reader sees

> **1. Sample Lab releases Orion 3**
> Two sentences on what the post says.
> *Also covered by: Sample Author, Sample Digest*

## Design

No new agent and no extra model call. The ranker already reads every post, so it also groups them.

```mermaid
flowchart LR
  posts[posts] --> rank([rank])
  covered[("covered in the<br/>last 7 days")] --> rank
  rank -- "main ID + same-story IDs" --> sanitize[sanitize]
  sanitize --> review["review<br/>main post only"]
  review --> page["one entry<br/>+ also covered by"]
  page -- "every link and the title" --> covered

  classDef agent fill:#ede7f6,stroke:#5e35b1,color:#1f1147
  classDef code fill:#fff3e0,stroke:#ef6c00,color:#3e2000
  class rank agent
  class posts,sanitize,review,page,covered code
```

| Step | Change |
| --- | --- |
| rank | each must-read is a main ID plus the IDs of posts on the same event. The main post is the lab's own, when there is one |
| rank | also reads the titles covered in the last 7 days, and skips those stories unless something new happened |
| sanitize | drops same-story IDs that are unknown, old or already used |
| gate | "also covered by" links obey the same link rules as every other link |
| memory | remembers the title and every link of a story, not only the main link |

**Same story** means the same event: one release, one paper, one incident. "Orion 3 released" and
"Orion 3 jailbroken" are two stories.

## What must never happen

- A post disappears because it was grouped. It is always linked under its story.
- The blurb uses a grouped post. The writer and the checker still see the main post only.

## Acceptance criteria

| ID | Criterion |
| --- | --- |
| S1 | Posts the ranker groups take one must-read, and the others appear under it as "also covered by" |
| S2 | A same-story ID that is unknown, old or already used is dropped by code |
| S3 | A grouped post does not appear again in the radar or the "level up" list |
| S4 | No link of a covered story is offered to the ranker again for 7 days |
| S5 | The ranker is shown the titles covered in the last 7 days |
| S6 | The gate rejects an "also covered by" link that no feed supplied |
| S7 | The writer and the checker see only the main post |
| S8 | A pick is not lost when the model puts the fence mark in front of its ID |

## Eval

Tests prove the code. Whether the model groups well needs an eval with a real model:

**E5 grouping**: 12 small sets of made-up posts. Six hold one event told twice. Six hold near misses, such as
a release and a later incident, or two versions of one product.
Target: at least 5 in 6 grouped, and no near miss merged.

## Not included

- Grouping inside the radar.
- Ranking a story higher because more sources cover it. Worth trying once E3 can measure it.
- Embeddings or a vector database. The list is about 60 short lines, and the ranker reads all of it.
