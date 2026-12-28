# Spec 005: useful or not useful

Rules: [constitution.md](../constitution.md).

## Problem

Nobody can say whether the ranker picks well. The ranking eval (E3) needs the reader's opinion, and until now
that meant writing a list of links by hand.

## Design

```mermaid
flowchart LR
  page["page<br/>Useful / Not useful"] --> browser["browser<br/>keeps the clicks"]
  browser -- "Save: one commit<br/>by the reader" --> file["evals/ratings/<br/>2026-12-28.json"]
  file --> e3["E3<br/>scores the ranker"]
```

| Step | What happens |
| --- | --- |
| Rate | Must-reads and radar posts have two buttons. A second click on the same button clears it |
| Save | Opens GitHub's new-file page with the ratings filled in. Without a repository, downloads the file |
| Score | E3 ranks that day's saved posts again and checks its picks against the ratings |

The file is `{"https://...": true, "https://...": false}`. No server, no account system and no tracking.
Anyone can click, but only someone with write access can commit to the repository.

## What must never happen

- Ratings change the brief on their own. They measure the ranker; a person decides what to change.
- A click leaves the browser before the reader presses Save.

## Acceptance criteria

| ID | Criterion |
| --- | --- |
| R1 | E3 reports the share of the ranker's rated picks that were useful. Unrated picks are not counted |
| R2 | E3 scores newest-first on the same ratings, and the ranker must beat it |
| R3 | Under 20 rated picks, E3 reports the score but neither passes nor fails the ranker |
| R4 | Without ratings, E3 is skipped and needs no keys |
| R5 | The daily run never reads the ratings |

The buttons are checked by hand in a browser: rate, change, clear, reload, save.

## Limits

- Only posts on the page can be rated, so E3 cannot see a good post that the ranker never showed.
- GitHub will not create a file that exists. To change a saved day, edit its file.
