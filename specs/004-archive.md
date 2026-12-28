# Spec 004: past editions

Rules: [constitution.md](../constitution.md).

## Problem

Each run overwrites the page. A reader cannot go back, a link shared today shows something else tomorrow,
and a visitor cannot see that the brief has been running.

## Design

| File in `docs/` | Holds | Written |
| --- | --- | --- |
| `index.html` | the latest edition, and a "Past editions" tab | every run |
| `2026-12-28.html` | that day's edition, with a link to the latest one | once, when it is published |

Both come from the same template. Past pages are plain files that later runs never touch, so the repository
grows by one small page a day. A second run on the same day replaces that day's edition.

## Acceptance criteria

| ID | Criterion |
| --- | --- |
| A1 | Every published edition gets its own page, named by its date |
| A2 | The latest page lists earlier editions, newest first |
| A3 | A later run, published or rejected, leaves past pages as they were |
| A4 | A past page holds its own edition only: no run log and no list to go stale |
| A5 | The list never offers a page that does not exist |

## Not included

Search, an RSS feed of editions, and rebuilding old pages when the template changes.
