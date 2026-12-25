## [1.1.0] — 2026-12-25 — book-driven knowledge + runtime gaps

### Added
- `run_id` on every event: deterministic run identity (task@position), resumed runs keep it, log-mixing detectable, mid-log reassignment refused.
- Dead-letter queue (`harness/deadletter.py`): park/poison/replay/drop with reasons; poison rule refuses auto-replay; every transition evented.
- Sensitive-data redaction (`harness/redaction.py`, OWASP LLM02): shaped tokens, credential assignments, PEM blocks; `RedactionFilter` wraps the event log; recursive, idempotent, allowlisted.
- Middleware chain (`harness/middleware.py`): pre/post around execution (never replaces the gate); RateLimiter (LLM10) + RedactingMiddleware reference implementations.
- Checkpoint schema versioning: `schema_version` + migration chain (v0->v1->v2), newer-version files refused loudly, `run_id` survives resume.
- Long-term memory (`harness/memory.py`): TTL'd (tick-based), provenance-tagged, explainable retrieval, user isolation, logged deletion, poison guard.
- MCP-shaped reference client/server (`harness/mcp_reference.py`, spec 2026-07-28 data layer): discover handshake, tools/list+call, error taxonomy as data, registry bridge with schema translation. Teaching reference, not a certified client.
- Context-efficiency metric in `evalrun` (verified successes per 1k tokens) + `ctx/1k` table column; experiments re-run.
- Ten-step quickstart (`examples/quickstart.py`): define->register->permissions->execute->events->checkpoint->interrupt->resume->evaluate->report, tested in CI.
- Labs 17-19 (skills registry+trust gate; workflow state machine with crash-resume equivalence; SLOs/error budgets from real run records), 3 simulators (skills/workflow/SLO), 9 lessons deepened with 20 quiz questions, 16 first-principles interview questions (150->166), attribution registry, book + concept registries.

### Fixed
- arXiv source verification: transient API failures no longer reported as fabricated citations (retries + UNRESOLVED-NETWORK distinct from UNRESOLVED-FAKE).
- Falsy-EventLog trap: `if events:` skipped the first append on an empty log (truthiness of `__len__`); sites now use `is not None`.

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
- Website: 34 pages — all 15 lessons rendered (handbook), Start Here, roadmap, learning paths, progress hub, labs, experiments, interviews, study mode (150-question bank with filters), flashcards with spaced repetition, four simulators, debugging playground, trace explorer, research library, dataset explorer; local search on every page (Ctrl/Cmd+K); dark mode follows the system preference; browser test suite in CI.
- Scheduled maintenance workflow for source re-verification; issue and PR templates; dependency security scanning.
- Implementation status registry: `data/implementation-status.json` + generated `docs/IMPLEMENTATION-STATUS.md` (a feature is VERIFIED only when an automated check exercised it).

### Changed
- n/a

### Fixed — 2026-12-16 website defect pass
- Roadmap and homepage module links pointed to `chapters/chapters/module-XX/…` (doubled path segment) — fixed in all three generators; a route validator (`scripts/check_routes.py`) now fails CI-style on dead routes and doubled segments.
- Roadmap lesson links now open website-native lesson pages instead of leaving the site for GitHub.
- Dataset explorer: `Source` fields rendered empty (URL extraction only matched parenthesized URLs); sources now extracted from bare URLs with license/observation notes, and the Harbor evaluation *framework* is separated from benchmark *datasets*.
- Lesson-internal relative links (`quiz.md`, `README.md`, `examples/*.py`) were 46 dead routes; they now resolve to the GitHub module directory view.

### Fixed
- Permissions: rules are the documented glob style, a rule or approval interface that raises no longer crashes a run, automatic approval is scoped to named tools, and destructive tools are no longer auto-approved in examples and labs.
- Agent loop: built without a policy it allows no tool call; unknown tools, invalid arguments and model errors end the run with a distinct outcome; a run deadline and a per-call tool timeout are separate.
- Timeouts: a call that exceeds its limit is abandoned, not stopped. A timed-out non-idempotent call has an unknown outcome, is never retried, and stays refused until someone settles it (`resolve_pending_operation`).
- Recovery: a checkpoint carries the task, its criteria, the remaining budget and the side-effect guards, so a resumed run is verified against the original criteria and does not repeat a completed side effect.
- Workspace: writes are atomic, symbolic links are refused, files and the workspace have size limits, and a sandbox removes only a directory it created.
- Metrics: cost per success is `None` (undefined) when nothing succeeded, and derived state reads each call's outcome from the event that closes it.
- Evaluation: reliability is the fraction of tasks passing every trial; undefined rates are `None`; every configuration is scored by one external evaluator, so agent-reported completion is never counted as success; the experiment factories are bound to the task they run, so the lazy task finally runs the lazy script (results regenerated); the CLI says plainly that `run --task` replays a scripted model that ignores the task text.
- Hosted provider: sends a bearer token from `HARNESS_API_KEY` and takes a configurable network timeout.

## Versioning promise

Releases are marked complete only when acceptance criteria in [ROADMAP.md](ROADMAP.md) pass. Anything not finished is listed in [PROGRESS.md](PROGRESS.md) under *Known limitations* — never silently dropped.
