# Changelog

All notable changes to Harness Engineering are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project aims for [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added — v0.1 Verified foundations
- Repository identity: README, AGENTS.md, ROADMAP, PROGRESS, GLOSSARY, REFERENCES, LICENSE (MIT), CONTRIBUTING, CODE_OF_CONDUCT, SECURITY, CITATION.cff.
- `docs/` engineering standards: ARCHITECTURE, PHILOSOPHY, EXECUTION-PLAN, DECISIONS, QUALITY-STANDARDS, content-registry spec.
- `research/` evidence base: SOURCES registry, literature review, competitive analysis, gap analysis, terminology map; collected repo metadata under `research/data/`.
- `scripts/collectors/` pipeline: GitHub and arXiv collectors with caching, rate limiting, deduplication, schema validation and provenance tracking.
- `harness/` MiniHarness v1: model provider interface, deterministic mock model, agent loop, tool registry with typed schemas, context manager with budgets and compaction, state store, checkpoints, permission policy, approval interface, sandbox adapter, planner/executor, verification engine, retry/timeout controller, token accounting, event recorder, replay, evaluation runner, CLI.
- Level 1 curriculum (modules 01–03) in `chapters/`.
- Labs 01–03.
- Zero-build static website core + GitHub Pages workflow.
- CI: pytest suite (offline), lint, link and metadata checks.

### Added — v0.2 Core engineering
- Modules 04–11 (Levels 2–3), labs 04–11, role learning paths and 30/60/90-day schedules.
- MiniHarness extensions exercised by labs: concurrency-safe tool execution, MCP-style tool discovery notes, orchestration graph, OpenTelemetry-style structured events.
- Cheatsheets and Mermaid architecture diagrams.

### Added — v0.3 Research laboratory
- `datasets/` catalog: 4 verified benchmark cards (SWE-bench, Terminal-Bench, Harbor, τ²-Bench) with licenses, schemas, acquisition instructions and limitations. Further cards (GAIA, AgentBench, security suites) are listed as future work in PROGRESS.md.
- `experiments/` adapters and the **Same Model, Different Harness** experiment suite: five harness configurations (A–E), incremental ablations, real executed offline results with raw JSON and processed reports; hosted-model extension labeled NOT RUN.
- `case-studies/` architecture studies of publicly documented agent systems (Codex, Claude Code, OpenHands, Gemini CLI, Goose, Aider, SWE-agent, Pydantic AI, LangGraph, OpenAI Agents SDK) with comparison.

### Added — v0.4 Career preparation
- `interviews/`: provenance-labeled question bank (150+ items), 25 runnable coding challenges with reference solutions and tests, 15 system-design cases, 10 take-home assignments, 10 mock interview sessions.
- `flashcards/`: 200-card spaced-repetition decks.
- Interview pathways for junior, mid-level, senior and research roles.

### Added — v1.0 track
- Labs 12–16, module 15 capstone prep, `capstones/` A/B/C with architecture docs, tests, threat models and evaluation methodology.
- Website: 7 simple pages (home, roadmap, labs, experiments, interviews, flashcards, simulator) in a plain one-column design; dark mode follows the system preference; flashcards app keeps progress locally. Site search and quizzes: not yet implemented (not claimed).
- Scheduled maintenance workflow for source re-verification; issue and PR templates; dependency security scanning.

### Changed
- n/a

### Fixed
- n/a

## Versioning promise

Releases are marked complete only when acceptance criteria in [ROADMAP.md](ROADMAP.md) pass. Anything not finished is listed in [PROGRESS.md](PROGRESS.md) under *Known limitations* — never silently dropped.
