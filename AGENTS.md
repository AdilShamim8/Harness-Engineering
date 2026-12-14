# AGENTS.md

Navigation map for AI coding agents and human contributors working in this repository. Detailed standards live in linked files — this file stays a map, not a manual.

## Repository purpose

An open-source handbook, roadmap and research laboratory for **AI harness engineering**: the discipline of building the runtime around a model — agent loops, tool execution, state, sandboxing, security, evaluation, observability — so agent work becomes reliable. Audience: students, AI engineers, agent infrastructure engineers, forward-deployed engineers, researchers, technical founders.

## Directory map

| Path | Contents |
| --- | --- |
| `chapters/` | The 15-module curriculum (4 levels). Each module has `lesson.md`, `quiz.md`, `interview-prep.md` and a runnable `examples/` directory. |
| `harness/` | MiniHarness — the reference Python runtime. Offline and deterministic by default. |
| `labs/` | 16 progressive hands-on labs. Each has `README.md`, `solution/` and `test_solution.py`. |
| `capstones/` | Three capstone projects (coding agent, enterprise workflow agent, research agent). |
| `paths/` | Role-based learning paths and 30/60/90-day schedules. |
| `research/` | Verified sources, literature review, competitive analysis, gap analysis. `research/SOURCES.md` is the evidence registry. |
| `datasets/` | Benchmark dataset catalog, cards, manifests, data dictionary. |
| `experiments/` | The **Same Model, Different Harness** suite: reproducible experiment runners, committed raw results and reports. |
| `case-studies/` | Publicly documented architecture studies of real agent systems. |
| `interviews/` | Question bank (provenance-labeled), coding challenges, system-design cases, mock interviews. |
| `flashcards/` | Spaced-repetition decks (JSON, Anker-compatible plain JSON). |
| `cheatsheets/`, `diagrams/` | Quick references and original diagrams (Mermaid). |
| `scripts/collectors/` | Data collection pipeline for public research metadata. |
| `tests/` | Cross-cutting quality tests (links, metadata consistency). |
| `website/` | Static learning website (no build step), deployed via GitHub Pages. |
| `docs/` | Architecture, philosophy, execution plan, decisions, quality standards. |

## Working rules for agents

1. **Read first:** [docs/QUALITY-STANDARDS.md](docs/QUALITY-STANDARDS.md) before writing content; [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) before changing `harness/`.
2. **Never fabricate.** No invented benchmarks, citations, star counts or interview experiences. Sources must exist in `research/SOURCES.md` with a verification status. Unsourced claims get flagged or removed.
3. **Provenance labels are mandatory** on interview content: `VERIFIED PUBLIC INTERVIEW EXPERIENCE`, `DERIVED FROM PUBLIC JOB REQUIREMENTS`, or `ORIGINAL PRACTICE QUESTION`.
4. **Offline first.** Everything under `harness/` and `labs/` must run with no API key, deterministic, on Python 3.10+. Network-dependent code goes behind clearly named optional adapters.
5. **Tests are part of the change.** Code changes without tests are incomplete. Run `pytest` before committing.
6. **One logical change per commit**, described message, no force-push, never rewrite published history.
7. **Labels:** simulated/synthetic material must say so. Never present a mock as real customer activity, a synthetic benchmark as a leaderboard score, or an unrun experiment as a result.
8. **Content registry:** module metadata lives in `data/curriculum.json` (single source of truth). Update the registry when adding modules, not just the markdown.

## Key commands

```bash
pip install -e ".[dev]"     # install with dev dependencies
pytest                      # run the offline test suite
pytest tests/test_links.py  # validate internal links and curriculum metadata
python -m harness.cli demo  # run the deterministic mock-model agent
```

## Session recovery

`docs/EXECUTION-PLAN.md` is the persistent, append-only work log with phase status. `PROGRESS.md` tracks completion state. If your session is interrupted, resume from those two files — do not re-plan from scratch.
