# Spec 007: loops that learn, and a graph that is checked

Rules: [constitution.md](../constitution.md). Background: [HARNESS.md](../HARNESS.md).

## Problem

A caught mistake is fixed and then forgotten, so the writer can make the same one every morning. The graph's
safety also depends on nobody wiring it wrongly.

## Design: the learning loop

```mermaid
flowchart LR
  check["check finds a fault<br/>in a first draft"] --> count["memory counts it<br/>by kind"]
  count -- "3 in 14 days" --> lesson["its lesson joins<br/>the writer's prompt"]
  lesson --> better["fewer such faults"]
  better -- "count falls" --> retire["the lesson leaves"]
```

- The checker names the kind of each fault: `added`, `stretched`, `attribution` or `other`. Code names `number`.
- Each kind has one lesson in `config/lessons.yaml`, written by a person. `other` has none.
- Memory decides **when** a lesson is used. It never decides what the lesson says.

Why not let a model write its own lessons? Feed text could then plant an instruction that comes back every
morning, and prompts rewritten by models tend to lose detail over time.

## Design: the graph

Memory gets its own two steps: `recall` runs first and `learn` runs last. Tests read the compiled graph and
check its shape, so a wrong edge fails the build.

## What must never happen

- Text from a feed or a model is stored and later used as an instruction.
- A loop runs without a limit.

## Acceptance criteria

| ID | Criterion |
| --- | --- |
| H1 | The kinds of fault in first drafts are remembered, whether or not the edition is published |
| H2 | A fault seen 3 times in 14 days puts its lesson in the writer's and the editor's prompts the next day |
| H3 | A lesson leaves once its fault is rare again |
| H4 | Every lesson comes from `config/lessons.yaml`, and memory stores only the kind and the count |
| H5 | No path reaches `publish` without the gate, and whatever writes text is followed by a check |
| H6 | Every loop in the graph passes through a check, and the worst case stays inside the call budget |
| H7 | A run that goes over its budget of model calls stops, and the last good page stays up |
| H8 | The README diagram matches the compiled graph, and its pictures show the real steps, agents and settings |
| H9 | The run log shows the faults caught and the lessons in use |

## Not included

- Learning from ratings. E3 uses them to judge the ranker, and a test must not be taught its own answers.
- Changing lessons, limits or models without a person.
