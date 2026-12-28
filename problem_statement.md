# Problem statement

## The problem

Keeping up with frontier AI means watching dozens of sources, and most of what they publish does not
change your work. The first answer was a brief built inside a chat session: ask for a refresh, and one
model fetched, picked and wrote in a single pass. It was useful, but:

- it only ran when someone asked
- nothing checked the written summary against the post it described
- it could repeat yesterday's pick, link to a blog's index page, or print a date like "late Nov"
- no one could see what a run did, what it cost, or why it chose what it chose

## Who it is for

One reader: an AI and data architect who builds enterprise AI agents. The profile lives in
[config/reader.yaml](config/reader.yaml) and can be changed for someone else.

## What we are building

Every morning, one static page:

- five ranked must-reads, each with a short blurb and why it matters to the reader
- one thing to try today
- a lab radar: the rest, grouped by lab
- a "level up" list from people worth learning from
- the health of every source, and a log of every run

It is also a tutorial multi-agent system: LangGraph for the graph, LangChain for the models, Langfuse
or LangSmith for the traces.

## What success looks like

| Question | Measure | Target |
| --- | --- | --- |
| Can it invent a link? | links on the page that no feed supplied | none, enforced by code |
| Are blurbs grounded? | planted errors caught (E2) | 90% or more, with 10% or fewer false alarms |
| Are the picks useful? | share of rated picks the reader found useful (E3) | 60% or more, and better than newest-first |
| Is it dependable? | what a bad run does to the page | nothing: yesterday's page stays |

## Not in version 1

Chat or follow-up questions, learning from read marks, X/Twitter, a vector database, email delivery,
and a redesign of the page.
