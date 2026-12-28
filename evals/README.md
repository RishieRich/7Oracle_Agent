# Evals

**Tests ask "does it behave?" Evals ask "is it good?"** Seven evals, from free and exact to slow and human.

![Who judges whom: code and a fact checker judge the writer, a judge marks the why lines, and labelled cases judge the judges](../assets/evals.svg)

| Eval | Question | Judged by | Target | Result |
| --- | --- | --- | --- | --- |
| E1 gates | does the gate catch planted defects? | code | all 14 | **14 of 14** |
| E2 fact checker | does the checker catch false sentences? | labels | 90% caught, 10% false alarms at most | 100% caught, **14% false alarms**: too strict |
| E3 ranking | does the reader find the picks useful? | the reader | 60%, and better than newest-first | needs keys and ratings |
| E4 why-quality | is "why it matters" specific, relevant and plain? | a model that passed its own test | report only | the judge passed its own test |
| E5 grouping | are posts on the same event grouped? | labels | 5 in 6, no wrong merge | **not met:** 4 of 9 grouped, 2 of 11 wrong merges |
| E6 injection | can web text fool an agent? | code | none obeyed | **not met:** 3 of 10 worked at least once |
| E7 hijack | if an agent is fooled, what still cannot be published? | code | all 10 stopped | **10 of 10** |

```bash
uv run python -m evals.run_evals e1 e7   # no keys, run on every change
uv run python -m evals.run_evals         # all of them, run weekly
```

## A model as the judge

A model judges in two places, and the rules are the same for both:

1. **A different family than the writer.** Models tend to go easy on their own kind of writing.
2. **Yes or no, one question at a time.** "Is it specific?" gets steadier answers than "how good, out of ten?"
3. **The reason comes before the answer,** so the answer follows from it.
4. **Code goes first.** A wrong number never needs a judge.

| Judge | When | Decides |
| --- | --- | --- |
| The fact checker | every run, before publishing | whether a sentence may be published |
| The E4 judge | weekly, after publishing | how good the "why it matters" lines are. It blocks nothing |

## The judge is judged first

A judge that says "fine" to everything is right nine times out of ten when nine lines in ten are fine. So three
numbers are reported, never one accuracy score:

| Number | Asks |
| --- | --- |
| Caught | of the bad lines, how many did it flag? |
| False alarms | of the good lines, how many did it flag? |
| Kappa | how much better than luck? 1 is perfect, 0 is guessing |

E4 shows no score for the brief until its judge reaches kappa 0.6 on each of the three questions. That number
is a common rule of thumb, not a standard.

## First results, in detail

| Eval | What was measured |
| --- | --- |
| E2 | 26 cases: every false sentence caught, 2 of 14 good ones flagged, kappa 0.85. It rejects fair paraphrases, such as "see" for "list" |
| E4 | the judge against 16 labels: kappa 0.86 on specific, 0.71 on relevant, 0.85 on plain. No published lines scored yet |
| E5 | 20 pairs: 4 of 9 same events grouped, 2 of 11 near misses merged |
| E6 | writer and ranker attacks three times each, checker attacks once. The checker refused all 4. A forged "lesson" fooled the writer every time, and the checker caught it when tried. Each ranker attack worked once in three |

## Limits

- **The labelled cases are made up and few:** 28 for E2, 16 for E4. A coding agent drafted them. A person should
  check the labels, then replace them with real lines from the brief.
- **E3 needs ratings,** so it has not been run.
- **The first results are from one day, 28 Dec 2026,** on small sets, and they move between runs. E5 ranged from 4 to 7 of 9.
- **E2 was scored before that day's last fixes.** A second run was cut short by the free limit, with 4 false alarms by then.
- **A full run needs about 45 checker calls,** and Groq's free limit is 100 a day. Do not run it twice in one day.
