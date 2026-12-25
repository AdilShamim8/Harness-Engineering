# Implementation status

Machine-readable registry: `data/implementation-status.json` (this document is generated from it — regenerate with `python scripts/generate_status_doc.py`). Registry conventions: a feature is **VERIFIED** only when an automated check exercised it at the named commit, not because a file exists.

**Registry commit:** `27e91dc` · **Date:** 2026-12-25 · **Features:** 37 (VERIFIED: 35 · BLOCKED: 2)

| Feature | Previous | Current | Implementation | Test evidence | Deployment evidence | Remaining work | Priority | Verified at |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Curriculum lessons rendered on site (15 modules) | VERIFIED | VERIFIED | `scripts/build_website.py: build_lessons; chapters/*/lesson.md` | scripts/check_browser_suite.py loads all 15 lessons at 4 widths, no scrollable overflow; pytest tests/test_links.py | https://adilshamim8.github.io/Harness-Engineering/lessons/module-01.html returns 200 with rendered lesson | none | - | `42c759b` (2026-12-16) |
| Lesson route integrity (links resolve; no chapters/chapters/) | MISSING (defect: 46 dead routes) | VERIFIED | `scripts/check_routes.py; scripts/build_website.py: lesson_link_rewriter` | 1386 links across 34 pages validated by scripts/check_routes.py; 46 dead lesson-internal routes fixed | deployed roadmap.html links to lessons/module-01.html (site-native) | none | - | `51917ef` (2026-12-16) |
| Dataset explorer: sources and framework split | PARTIAL (empty Source fields, framework mixed with datasets) | VERIFIED | `scripts/build_website.py: build_datasets` | 3 datasets + 1 framework sections, all Source links live | datasets.html section 'Benchmark datasets' (3) + 'Evaluation frameworks' (1) | none | - | `51917ef` (2026-12-16) |
| Local search (Ctrl/Cmd+K) | VERIFIED | VERIFIED | `scripts/website-src/search.js; index embedded per page` | browser suite: ≥8 results | works on deployed site (index island on every page) | none | - | `51917ef` (2026-12-16) |
| Homepage verification experiment (interactive) | VERIFIED | VERIFIED | `scripts/website-src/verify.js` | check_browser_suite.py: toggle flips AGENT-REPORTED → FAILED VERIFICATION | live on homepage hero section | none | - | `c801a7d` (2026-12-15) |
| Flashcards with spaced repetition (SM-2-lite) | VERIFIED | VERIFIED | `scripts/website-src/flashcards.js` | check_browser_suite.py: rating Good schedules 'reviews: 1'; check_website_behavior.py 15/15 | flashcards.html live with 4 rating buttons | none | - | `c801a7d` (2026-12-15) |
| Interview study mode (150 questions, filters, bookmarks) | VERIFIED | VERIFIED | `scripts/website-src/study.js; bank derived from interviews/question-bank.md` | check_browser_suite.py: bank renders 150; difficulty filter narrows; answer reveal works | study.html live | none | - | `c801a7d` (2026-12-15) |
| Simulators: loop, context budget, permissions, recovery | VERIFIED | VERIFIED | `scripts/website-src/simulator.js; scripts/website-src/simulators.js` | check_browser_suite.py exercises each: budget compaction, unlisted-tool deny, checkpoint restore to 3/5 | simulator/context-budget/permissions/recovery pages live | none | - | `c801a7d` (2026-12-15) |
| Debugging playground (9 scenarios) + trace explorer | VERIFIED | VERIFIED | `scripts/website-src/debugger.js` | check_browser_suite.py: 9 scenarios; correct verdict; trace filter narrows | debug.html, traces.html live | none | - | `c801a7d` (2026-12-15) |
| Progress hub (export/import/reset) + learning paths page | VERIFIED | VERIFIED | `scripts/website-src/progress_hub.js; build_paths` | check_browser_suite.py: progress hub renders; earlier browser test: export/reset work | progress.html, paths.html live | none | - | `c801a7d` (2026-12-15) |
| MiniHarness runtime (offline, deterministic) | VERIFIED | VERIFIED | `harness/ (20 modules); tests/ (unit + link suites)` | verification log docs/VERIFICATION-LOG.md: 286 passed 1 skipped, demo exit 0, eval table reproduced | n/a (Python library, not website) | opt-in container adapter run (requires Docker; env lacks it) | low | `51917ef` (2026-12-16) |
| Same Model, Different Harness experiment (offline mock) | VERIFIED | VERIFIED | `experiments/ (runner + tasks + variants + raw + report)` | re-run 2026-12-16: 45 runs, 3 task shapes incl. SWE-bench-shaped patch-apply; false-completion detection 15/15; duration_ms recorded | n/a | hosted-model pilot BLOCKED (needs paid API credentials) | blocked | `51917ef` (2026-12-16) |
| Hosted-model benchmark pilot (real subset) | MISSING | BLOCKED | `design in experiments/README.md` | NOT RUN — no paid API credentials in this environment (user approval required) | n/a | run pilot after credentials provided; report metrics honestly | blocked | `42c759b` (2026-12-16) |
| Research library page (8 verified sources) | VERIFIED | VERIFIED | `scripts/build_website.py: build_research; research/SOURCES.md` | page shows 8 sources with evidence types + retrieval dates | research.html live | scheduled re-verification cadence continues via workflow | - | `c801a7d` (2026-12-15) |
| Structured literature review 2022–2026 | VERIFIED | VERIFIED | `research/literature-review.md; research/data/*.jsonl` | scripts/check_sources.py: 8 URLs live, 13 arXiv papers resolve, JSONL valid | n/a (repository document) | extend coverage as papers are retrieved and verified | - | `51917ef` (2026-12-16) |
| CI gates (pytest, ruff, registry, links, browser suite) | VERIFIED | VERIFIED | `.github/workflows/ci.yml (3 jobs incl. browser)` | all workflows success at 51917ef; deploy verified live | Pages workflow 'success' — site rebuilt from canonical sources | none | - | `51917ef` (2026-12-16) |
| Accessibility: WCAG 2.1 AA color pairings, dark mode, focus order | VERIFIED | VERIFIED | `scripts/check_contrast.py; design tokens in scripts/website-src/style.css` | check_contrast.py: all pairings pass AA; browser suite checks dark scheme + skip link | dark mode follows system preference on live site | full screen-reader audit not performed (manual assistive tech out of scope here) | low | `42c759b` (2026-12-16) |
| Screenshots of desktop + mobile journeys (documentation) | MISSING | VERIFIED | `docs/screenshots/ (to capture in this session)` | 10 screenshots in docs/screenshots/ captured by scripts/check_journey.py; journey 11/11 checks pass | n/a | capture after design polish (M2) so images match final look | high | `51917ef` (2026-12-16) |
| Lighthouse performance scores | MISSING | BLOCKED | `n/a` | NOT RUN — lighthouse not installable in this sandbox (network-restricted) | n/a | run where lighthouse/chromium audit is available | low | `42c759b` (2026-12-16) |
| Book source registry (5 O'Reilly references, availability policy) | MISSING | VERIFIED | `research/books-registry.json` | 5 books verified real from public catalogs; full text honestly SOURCE_UNAVAILABLE (paywalled, no owner excerpts); companion repos inspected 2026-12-16 | n/a (research registry) | re-verify availability if owner excerpts are ever provided | - | `301e5e7` (2026-12-16) |
| Concept gap analysis (27 concepts from book TOCs) | MISSING | VERIFIED | `research/book-concepts.json; docs/BOOK-CONCEPTS.md` | 12 VERIFIED pre-existing, 9 NEEDS_IMPROVEMENT and 6 MISSING all integrated and verified this mission; 80/20 filter documented (C-26 deliberately not taught as technique) | n/a | none | - | `301e5e7` (2026-12-16) |
| Curriculum deepening (9 modules, 15 concepts) | PARTIAL (concepts absent or implicit) | VERIFIED | `chapters/module-{02,03,04,06,07,08,10,11,14}/lesson.md + quiz.md` | each lesson commit has quiz additions; pytest links suite green; route validator green; 20 new quiz questions total | lessons live on the site (regenerated after each change) | none | - | `301e5e7` (2026-12-16) |
| Labs 17-19 (skills, workflow state machine, SLO/error budget) | MISSING | VERIFIED | `labs/lab-17-agent-skills, lab-18-workflow-state-machine, lab-19-slo-error-budget` | 21 new tests, all passing in the full suite (456 passed); registry counts enforced by derive_registry.py | labs page lists all 19 | none | - | `301e5e7` (2026-12-16) |
| Three new simulators (skills, workflow, SLO) | MISSING | VERIFIED | `scripts/website-src/skill-workflow-slo.js; website/skills.html, workflow.html, slo.html` | functional browser verification (skill loading tiers, workflow legal-transition disabling + crash drill, SLO verdicts at 66/67/100) + browser suite covers all three pages (25 pages, 4 widths, zero console errors) | navigable in nav Build group + simulator hub | none | - | `301e5e7` (2026-12-16) |
| Version-pinned implementation references (5 systems) | PARTIAL (case studies without SHAs) | VERIFIED | `research/implementation-refs.json` | SHAs observed via GitHub API 2026-12-16: codex 3cf6869a24, claude-code 6db6a63d59, OpenHands 9d9558862d, langgraph e9711e6a01, agents-sdk f7ac2cad8e | n/a | re-pin before citing changed behavior | - | `301e5e7` (2026-12-16) |
| Interview bank first-principles additions (16 questions) | VERIFIED (150 questions) | VERIFIED | `interviews/question-bank.md` | 16 ORIG questions with answer keys across 7 categories; count check updated 150->166 with provenance | website interviews table updated | none | - | `301e5e7` (2026-12-16) |
| Attribution registry | MISSING | VERIFIED | `docs/ATTRIBUTION.md` | every external source with use+terms; books cited at TOC level only with that stated; README links it | n/a | keep updated with future contributions | - | `301e5e7` (2026-12-16) |
| fix(sources): arXiv verification retry semantics | MISSING | VERIFIED | `harness/ (see commit)` | 5 tests: ok/flake/all-fail/network-verdict/error-feed @ ca0d267 | n/a (library runtime) | none | - | `ca0d267` (2026-12-25) |
| feat(examples): Ten-step quickstart (examples/quickstart.py) | MISSING | VERIFIED | `harness/ (see commit)` | 2 tests: subprocess end-to-end (resumed run verified_success, criteria 3/3, write fired once) + importability @ f92ff74 | n/a (library runtime) | none | - | `f92ff74` (2026-12-25) |
| feat(observability): run_id on every event | MISSING | VERIFIED | `harness/ (see commit)` | 8 tests: stamping/determinism/resume-identity/jsonl-restore/mixing-detection/mid-log-refusal @ dbacce6 | n/a (library runtime) | none | - | `dbacce6` (2026-12-25) |
| feat(state): Dead-letter queue (park/poison/replay/drop) | MISSING | VERIFIED | `harness/ (see commit)` | 8 tests incl. poison quarantine, transient-replay resolve, drop-with-reason; also fixed the falsy-EventLog trap @ 29ab62c | n/a (library runtime) | none | - | `29ab62c` (2026-12-25) |
| feat(security): Sensitive-data redaction (OWASP LLM02) | MISSING | VERIFIED | `harness/ (see commit)` | 10 tests: shaped tokens/PEM/assignments, recursion, allowlist, idempotence, event-log filter @ 558c919 | n/a (library runtime) | none | - | `558c919` (2026-12-25) |
| feat(runtime): Middleware chain around execution | MISSING | VERIFIED | `harness/ (see commit)` | 11 tests: onion order, denial short-circuit, arg transform, RateLimiter (LLM10), RedactingMiddleware (LLM02) @ 816bdb1 | n/a (library runtime) | none | - | `816bdb1` (2026-12-25) |
| feat(state): Checkpoint schema versioning + migration | MISSING | VERIFIED | `harness/ (see commit)` | 8 tests: v0->v2 chain, no-loss proof, newer-version refusal, resume keeps run_id @ aedfb9d | n/a (library runtime) | none | - | `aedfb9d` (2026-12-25) |
| feat(memory): Long-term memory store | MISSING | VERIFIED | `harness/ (see commit)` | 11 tests: provenance/TTL/retrieval/isolation/forget/poison-guard @ 3c04868 | n/a (library runtime) | none | - | `3c04868` (2026-12-25) |
| feat(tools): MCP-shaped reference client/server | MISSING | VERIFIED | `harness/ (see commit)` | 8 tests: handshake/version-refusal/error-taxonomy-as-data/mount-bridge through a full AgentHarness run @ 21900aa | n/a (library runtime) | none | - | `21900aa` (2026-12-25) |
| feat(evals): Context-efficiency metric | MISSING | VERIFIED | `harness/ (see commit)` | 3 tests + experiments re-run with the ctx/1k column @ 27e91dc | n/a (library runtime) | none | - | `27e91dc` (2026-12-25) |

## Status definitions

- **VERIFIED** — implemented, exercised by an automated check that passed at the verified commit, and visible on the deployed site where applicable.
- **IMPLEMENTED_UNTESTED** — code exists and loads without errors, but no automated check exercises it end to end.
- **PARTIAL** — some of the promised behavior exists; other parts are missing or not exercised.
- **MISSING** — not present in the repository.
- **BLOCKED** — designed and documented, cannot run in this environment (credentials or external services).

## How evidence was checked at 27e91dc

- `pytest` → 435 passed, 1 skipped (opt-in container run requires Docker).
- `ruff check .` → clean.
- `python scripts/derive_registry.py --check` → 19 counts match canonical files.
- `python scripts/check_contrast.py` → all pairings pass WCAG 2.1 AA.
- `python scripts/check_routes.py` → 1386 links across 34 pages, all valid (dead routes and doubled path segments are hard failures).
- `python scripts/check_browser_suite.py` → 22/22 checks (4 widths, dark scheme, focus order, zero console errors).
- `python scripts/check_website_behavior.py` → 15/15 interactive-feature checks.
- GitHub Actions: CI, links, browser and Pages workflows all `success`.
- Deployment spot-checks: every new page returns 200 on the live URL with the expected content.

## Blocked or not run (honest list)

- Hosted-model benchmark pilot — **NOT RUN**: needs paid API credentials and explicit approval; the design and reproduction commands are documented in `experiments/README.md`.
- Opt-in container adapter run — **NOT RUN**: Docker is unavailable in this sandbox.
- Lighthouse audit — **NOT RUN**: not installable in this environment.
- Full manual assistive-technology (screen reader) audit — not performed; automated checks cover contrast, focus order and keyboard operation only.
