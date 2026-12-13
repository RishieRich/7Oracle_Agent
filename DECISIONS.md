# Decisions

## Design

1. **Fixed workflow, not a supervisor agent.** The steps never change order, so routing by model adds cost and failure modes.
2. **Agents return IDs; code maps them to links.** An invented link cannot reach the page.
3. **The checker is from a different model family than the writer**, to avoid shared blind spots.
4. **Numbers are checked by code**, not by a model.
5. **SQLite memory, no vector database.** Lookups are exact.
6. **Langfuse built in, LangSmith by environment variables.** Both have free tiers.
7. **A failed gate keeps the previous page.**

## Changes made while building

8. **Every source is a feed, so there is no `scout` agent.** The old search lane existed because the chat
   sandbox could reach only GitHub. All 14 searched sources publish RSS. Google Search grounding is also
   not on Gemini's free tier.
9. **`python -m brief` instead of a Makefile.** Windows has no `make`.
10. **One folder per agent** holding its code and prompt, instead of separate `nodes/` and `prompts/` trees.
11. **Write and check are one subgraph per must-read.** Each item gets its own retry loop.
12. **Memory stores picks only.** Verdicts are already in `data/<date>.json`.
13. **Checkpoints are not committed.** They grow every day and are only needed to resume a local run.
14. **The window counts calendar days.** Many feeds stamp posts at midnight, and an hour-based window
    dropped them at the 06:00 run.
15. **Page text is capped near 2K tokens** (the draft spec said 6K) to fit Groq's free limit.
16. **Gemini runs at its default temperature**, as Google advises for its Gemini 3 models.
17. **A blurb that fails the check is replaced by the feed's own summary.** A model paraphrase would be unchecked.
18. **The "covers" dates are computed by code**, not written by the editor.
19. **Graph state is plain dicts; Pydantic sits at the model boundary**, which keeps checkpoints simple.
20. **Scheduled workflows skip until the API key secrets exist**, instead of failing every night.
