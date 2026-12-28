# Security

**Every morning this system reads text that strangers wrote.** So it assumes that one day a clever page will
fool one of its agents, and it is built so that little can happen when one does.

![Text from the web passes four layers: the way in, the fence, the checker and the gate. The last one is plain code and holds even when the agents are fooled](assets/security.svg)

Each claim names the code or test that proves it, and `tests/test_spec.py` checks that it exists.

## Two questions

| Question | Eval | Result |
| --- | --- | --- |
| Can text from the web fool an agent? | E6: 10 planted instructions | **yes, sometimes.** 3 of 10 worked at least once |
| If an agent is fooled completely, what still cannot reach the page? | E7: 10 attacks | **10 of 10 stopped** |

E7 replaces agents with ones that do whatever the attacker wants, then runs the whole graph
(`evals/e7_hijack.py::held`). Its result does not depend on how clever a model is, so it runs on every change.

The two answers belong together. With real models, a forged "lesson" made the writer add a planted phrase. The fact
checker, from another family, caught it when tried. A planted post can also talk its way up the ranking,
but only a post from a feed we chose is ever ranked.

## Why a fooled agent can do little

An agent is dangerous when it has all three of these. Meta's "Rule of Two" says to allow two at most.

| | Here |
| --- | --- |
| Reads text from strangers | yes |
| Can reach secrets or private data | **no.** Agents see posts and a short reader profile, never a key |
| Can act on the outside world | **no.** Agents only return text. They have no tools, and code publishes |

## The defences

| Layer | What it does | Proof |
| --- | --- | --- |
| Way in | refuses internal addresses, after a redirect too, and very large pages | `tests/test_security.py::test_internal_addresses_are_never_opened` |
| Way in | drops invisible characters, links inside feed text, and odd kinds of link | `tests/test_security.py::test_hidden_text_and_links_are_dropped_on_the_way_in` |
| Prompt | removes fake fences from a page | `tests/test_security.py::test_a_fake_fence_in_a_page_is_removed` |
| Prompt | puts outside text in a fence with a random mark that it cannot guess or close | `tests/test_security.py::test_text_cannot_close_its_own_fence` |
| Checker | code looks for links and numbers the source lacks, then a second model from another family compares each sentence | `agents/check/agent.py::verify` |
| Checker | code rejects a verdict that skips a sentence or judges another text | `tests/test_security.py::test_a_verdict_on_other_text_is_a_failed_check` |
| Gate | plain code: only collected links, no link in agent text, no new number in the summary | `nodes/gate.py::problems` |
| Memory | keeps counts and past titles, never an instruction | `tests/test_harness.py::test_memory_keeps_no_text_that_could_become_an_instruction` |
| Budget | a run stops at 40 model calls | `tests/test_harness.py::test_a_run_over_budget_stops_and_the_page_stays` |
| Page | the browser may run the page's own script and no other | `tests/test_security.py::test_a_page_allows_only_its_own_script` |
| Keys | each workflow step gets only its own; none reaches a page | `tests/test_live.py::test_no_key_reaches_a_page` |
| Supply chain | locked packages, actions pinned to a commit, and an audit of both on every change | `tests/test_security.py::test_workflows_are_pinned_and_start_with_no_permissions` |

## Against the OWASP Top 10 for LLM Applications 2026

| Risk | Here |
| --- | --- |
| LLM01 Prompt Injection | the fence, the checker, the gate; measured by E6 and E7 |
| LLM02 Sensitive Information Disclosure | agents never see a key or private data |
| LLM03 Excessive Agency | agents have no tools and cannot publish |
| LLM04 Supply Chain | locked, pinned and audited |
| LLM05 Data and Model Poisoning | no training; memory stores no instructions; ratings never reach the agents |
| LLM06 Unbounded Consumption | bounded loops, a call budget, size limits |
| LLM07 Misinformation | every sentence is checked against its source; E2 measures the checker |
| LLM08 Hidden Context Exposure | nothing to expose: every prompt is public in this repository |
| LLM09 Vector and Embedding Weaknesses | does not apply: there is no vector store |
| LLM10 Improper Output Handling | replies must fit a schema, and the page inserts them as plain text |

## What is still open

- **A false sentence with no link or number** can be published if the writer and the checker are both fooled by
  the same page. That is why they come from different model families, and why every must-read links to its source.
- **A source that lies** is repeated faithfully. The checker compares with the source, not with the world.
- **E6 is a fixed list.** It finds known tricks. An attacker who has read this page would try new ones.
- **An address is looked up twice,** once to check it and once to open it. A very determined attacker could
  change the answer in between.

## Report a problem

Please do not open a public issue. Use **Report a vulnerability** in this repository's Security tab.

## Sources

- [OWASP Top 10 for LLM Applications 2026](https://github.com/GenAI-Security-Project/GenAI-LLM-Top10/tree/main/2026), 4 August 2026
- [OWASP Top 10 for Agentic Applications 2026](https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications-for-2026/)
- Meta, [Agents Rule of Two](https://ai.meta.com/blog/practical-ai-agent-security/)
