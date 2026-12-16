# Attribution registry

Every external source this repository's public content draws on, with what
was used and under what terms. This registry exists so a reviewer can audit
each attribution claim in one place.

**Policy (binding for all future contributions):** licensed book text is
never quoted, republished or summarized-at-substitution-length; public
TOCs, catalog records, and authors' public companion repositories are cited
and linked only; original educational material is our own; no credentials
or private notes are committed.

## Five O'Reilly books (the mission's references)

All five were **assessed, verified as real publications, and NOT accessed**
beyond public catalog metadata — the licensed text is paywalled and no owner
excerpts were provided in the working environment. Full availability record:
`research/books-registry.json`.

| Book | Authors | What we used | What we did NOT use |
| --- | --- | --- | --- |
| [Harness Engineering](https://www.oreilly.com/library/view/harness-engineering/9781809204158/) (ISBN 9781809204158) | Nicole Koenigstein | public chapter titles (12, from the author's companion repo README); chapter-title-level corroboration of concepts | any chapter text, exercises, figures, code |
| [An Illustrated Guide to AI Agents](https://www.oreilly.com/library/view/an-illustrated-guide/9798341662681/) (ISBN 9798341662681) | Maarten Grootendorst & Jay Alammar | public chapter titles (10, from the official companion repo) | any illustrations, text, or notebook code |
| [Agent Skills](https://www.oreilly.com/library/view/agent-skills/0642572327590/) (ISBN 0642572327590) | Lucas Soares | three early-release chapter titles visible on public O'Reilly pages | chapter content |
| [Building Applications with AI Agents](https://www.oreilly.com/library/view/building-applications-with/9781098176495/) (ISBN 9781098176495) | Michael Albada | the companion repo's public structure (observability + evaluation layout) as an existence proof of a pattern | the book's text or the repo's code |
| [Agentic Reliability Engineering](https://www.oreilly.com/library/view/agentic-reliability-engineering/0642572294809/) (ISBN 0642572294809) | Dávid Jámbor | title, subtitle and one early-release chapter title from public pages | chapter content |

Where the curriculum cites these books (e.g. Module 04 §4.5, Module 08
§4.5, Module 10 §4.5, Module 14 §4.3), the citation is to the *chapter
title as a verified TOC entry* and states that the content was not
accessed — corroboration of a concept's existence, never a content claim.

## Public companion repositories (authors' own code)

| Repository | Observed | Use |
| --- | --- | --- |
| [Nicolepcx/harness_engineering](https://github.com/Nicolepcx/harness_engineering) | 2026-12-16 | TOC extraction; cited, never copied (no LICENSE file — reference-only) |
| [HandsOnLLM/An-Illustrated-Guide-To-AI-Agents](https://github.com/HandsOnLLM/An-Illustrated-Guide-To-AI-Agents) | 2026-12-16 | TOC extraction; pedagogy observation; cited, never copied |
| [michaelalbada/BuildingApplicationsWithAIAgents](https://github.com/michaelalbada/BuildingApplicationsWithAIAgents) | 2026-12-16 | repository structure observed (observability/eval layout); cited, never copied |

## Primary sources (pre-existing, already in `research/SOURCES.md`)

OpenAI's harness-engineering essay, Anthropic's effective-harnesses post,
the Martin Fowler article, openai/codex and anthropics/claude-quickstarts
repos, harbor-framework/harbor — each with retrieval dates, licenses and
star observations recorded in `research/SOURCES.md` (re-verified 2026-12-16
by `scripts/check_sources.py`: 8/8 URLs live).

## Research citations

13 arXiv identifiers across `research/literature-review.md` — all
resolved against the arXiv API on 2026-12-16 (`scripts/check_sources.py`
enforces it; a fabricated reference is a hard CI failure).

## Version-pinned implementation references

`research/implementation-refs.json`: Codex, Claude Code, OpenHands,
LangGraph, OpenAI Agents SDK — each pinned to a commit SHA observed
2026-12-16, with behavioral/documentation-level claims only.

## What is original here

All lessons, quizzes, labs (01–19), simulators, diagrams (mermaid/SVG),
interview questions (ORIG provenance), and the website — written for this
repository. Where an idea is standard engineering practice (control
plane/execution plane from network engineering; state machines; SLOs and
error budgets from SRE), the lesson text explains it in our own words with
cross-checks to the primary sources above, not to any book's phrasing.

## What is deliberately NOT here

- No full book summaries that could substitute for the books.
- No copied illustrations, tables, exercises, or code from the books.
- No private reading notes, session cookies, or credentials (see
  `SECURITY.md`; token hygiene handled out-of-band).
