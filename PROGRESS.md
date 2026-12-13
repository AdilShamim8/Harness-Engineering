# Progress

Completion state of the Harness Engineering project. Updated at the end of every working session; the detailed work log lives in [docs/EXECUTION-PLAN.md](docs/EXECUTION-PLAN.md).

**Last updated:** 2026-12-13 · **Current release target:** v1.0

## Learner progress checklist

Check off modules as you complete them. Each module is done when you can pass its quiz **and** complete its lab without looking at the solution.

- [ ] Level 1
  - [ ] Module 01 — Harness engineering fundamentals
  - [ ] Module 02 — Agent loops and lifecycle
  - [ ] Module 03 — Specifications and context
- [ ] Level 2
  - [ ] Module 04 — Tools, MCP and skills
  - [ ] Module 05 — State and memory
  - [ ] Module 06 — Execution environments
  - [ ] Module 07 — Planning and orchestration
- [ ] Level 3
  - [ ] Module 08 — Security and governance
  - [ ] Module 09 — Evaluation and verification
  - [ ] Module 10 — Observability and debugging
  - [ ] Module 11 — Distributed and multi-agent systems
- [ ] Level 4
  - [ ] Module 12 — Performance and economics
  - [ ] Module 13 — Long-running agents
  - [ ] Module 14 — Research and harness optimization
  - [ ] Module 15 — Production capstones and career preparation

## Project status by area

| Area | Items | State |
| --- | --- | --- |
| Root meta files (README, AGENTS, ROADMAP, GLOSSARY, LICENSE, CONTRIBUTING, …) | 16 | ✅ done |
| `docs/` engineering standards and plans | 6 | ✅ done |
| `research/` verified sources, reviews, analysis | 8 | ✅ done |
| `scripts/collectors/` research data pipeline | 6 | ✅ done |
| `harness/` MiniHarness runtime + tests | 20 modules / 60+ tests | ✅ done |
| `chapters/` 15 curriculum modules | 15 | ✅ done |
| `paths/` role paths + schedules | 8 | ✅ done |
| `labs/` progressive labs | 16 | ✅ done |
| `capstones/` capstone projects | 3 | ✅ done (offline scope; see each capstone's "production hardening" section) |
| `datasets/` benchmark catalog + cards | 12 cards | ✅ done |
| `benchmarks/` + `experiments/` Same Model, Different Harness lab | 1 experiment suite | ✅ done — deterministic offline runs executed; hosted-model extension labeled NOT RUN |
| `case-studies/` architecture studies | 11 | ✅ done |
| `interviews/` question bank, challenges, cases, mocks | 6 units | ✅ done — long-term content targets met for v1.0 |
| `flashcards/` spaced-repetition decks | 8 decks / 200 cards | ✅ done |
| `cheatsheets/` + `diagrams/` | 10 | ✅ done |
| `website/` static learning site | 20+ pages | ✅ done — deployed via GitHub Pages |
| `.github/` CI, templates, Pages workflow | 7 | ✅ done |
| `tests/` link & metadata quality tests | 3 | ✅ done |

## Known limitations (honest inventory)

1. **Benchmark experiments use the deterministic mock model.** All `experiments/` results are real executions, but of an offline scripted model on synthetic tasks — they demonstrate harness *effects*, not frontier-model performance. The hosted-model extension is documented but **NOT RUN** (requires paid API credentials); every such file says so and includes the exact reproduction command.
2. **Interview content is original practice material.** Nothing is claimed to be a real company question. Provenance labels are on every item; job-requirement frequencies come only from the small collected sample (see `interviews/README.md` for sampling limitations).
3. **Case studies rely on public documentation and source code** at the time of retrieval (dates recorded per study). Proprietary internals are explicitly marked as unknown, never speculated.
4. **The website is a zero-build static site** — chosen for robustness and offline readability (decision ADR-007). No client-side execution of user-provided code; the agent-loop simulator is a hand-written deterministic JavaScript model.

## Next highest-priority work

1. Real hosted-model pilot of the Same Model, Different Harness experiment (requires API credentials; design ready).
2. Expand the evidence registry with longitudinal re-verification (scheduled workflow exists; data accumulates over time).
3. Community feedback loop: first external contributors, good-first-issue triage.
