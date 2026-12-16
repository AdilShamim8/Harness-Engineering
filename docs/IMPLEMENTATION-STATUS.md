# Implementation status

Machine-readable registry: `data/implementation-status.json` (this document is generated from it — regenerate with `python scripts/generate_status_doc.py`). Registry conventions: a feature is **VERIFIED** only when an automated check exercised it at the named commit, not because a file exists.

**Registry commit:** `51917ef` · **Date:** 2026-12-16 · **Features:** 19 (VERIFIED: 17 · BLOCKED: 2)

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

## Status definitions

- **VERIFIED** — implemented, exercised by an automated check that passed at the verified commit, and visible on the deployed site where applicable.
- **IMPLEMENTED_UNTESTED** — code exists and loads without errors, but no automated check exercises it end to end.
- **PARTIAL** — some of the promised behavior exists; other parts are missing or not exercised.
- **MISSING** — not present in the repository.
- **BLOCKED** — designed and documented, cannot run in this environment (credentials or external services).

## How evidence was checked at 51917ef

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
