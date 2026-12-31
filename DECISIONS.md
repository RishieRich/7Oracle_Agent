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

## Changes on 28 Dec 2026

21. **The checker reads all text written for the page**, not just blurbs. Facts are held to the source; advice may hold
    opinions but no new claims about the post.
22. **When an item fails, "why" becomes a fixed line.** It used to show the ranker's reason, which no model had checked,
    so the ranker no longer writes one.
23. **Gemini, Cloudflare, NVIDIA and Ollama share one OpenAI-compatible client**, instead of a package for each.
24. **A role can have a backup model.** Free tiers run out, and a spare is better than a missed morning.
25. **Ollama means local Ollama.** Its cloud docs say structured output is not supported there.
26. **Models are grouped in suites, one file each**, picked by `BRIEF_MODELS`. Whole suites can be compared and
    tested, which loose settings cannot. An environment variable works the same for runs, evals and GitHub.
27. **Specs are linked to tests by ID**, with a pytest marker and one small test, instead of a spec framework.
28. **`doctor` asks for structured output**, because a model can answer "OK" and still fail every real call.
29. **Lint limits how complex a function can be**, so code that does two jobs fails the build.
30. **The ranker groups stories, not a separate agent.** It already reads every post, so grouping costs no extra call.
31. **Past pages are written once and never rebuilt.** Rebuilding them all daily would grow the repository fast, and an
    archive should show what was published.
32. **Ratings are saved as a commit by the reader, not sent to a server.** It costs nothing, needs no account system, and
    only someone with write access can add them.
33. **A second run on a day replaces that day's edition.** Counting the morning's stories as covered made a rerun
    publish leftovers.
34. **Vercel serves the page; GitHub Actions runs the agents.** It replaces GitHub Pages. The upload uses Vercel's own
    command, because its free plan can refuse deployments triggered by a bot's commit.
35. **Lessons are written by a person; memory only switches them on and off.** A model that writes its own rules can be
    fed one by a web page.
36. **Memory is two steps in the graph**, `recall` and `learn`, instead of calls hidden inside other steps.
37. **A run has a budget of model calls.** Every loop is bounded already; this catches a mistake in the wiring.
38. **Defences that matter are code.** A model that scans for attacks reads the same text, so it can be fooled the same
    way, and it costs a call per post.
39. **E7 assumes every agent can be fooled.** It gives an exact answer today, without keys, however clever the attack.
40. **Outside text sits in a fence with a random mark.** A page could copy the checker's own headings before.
41. **The E4 judge gives no score until it agrees with labelled lines.** An untested judge only looks like evidence.
42. **The checker's model is also the E4 judge.** It is already from another family than the writer, and needs no new key.
43. **A busy model is left quickly, and only the last one in line gets patience.** On the first real run the writer model was
    overloaded, and six patient retries kept the run waiting for minutes with a working backup ready.
44. **The checker and the writer read exactly the same text.** The writer also saw the post's date and source, so
    the checker rejected true dates.
45. **The ranker is a Gemini Flash-Lite model.** It is fast and does not use up Groq's limit of 100 requests a day. On grouping
    it is no better than gpt-oss-20b, which is now its backup.
46. **Lessons go in an agent's instructions, not in its message.** A page forged a "lessons" heading and the writer believed it.
47. **Cloudflare replaces Hugging Face as the checker's backup,** because Hugging Face no longer has a free allowance that is of use.
48. **The page shows kinds of fault, never the rejected draft.** The draft would be the better story, but it is exactly
    the text that failed the check.
49. **"Behind the scenes" is built from what each step recorded,** not written by a model. A model's account of its own
    work would need a fact checker too.
50. **Models are recorded from their replies, not from the settings.** The backup often does the work.
