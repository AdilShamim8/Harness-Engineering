# Harness Engineering — Final Gap Closure and Verification Report

**Date:** 2026-12-16 · **Final commit:** `eb627e0` (105 commits since mission start `0b438db`, each committed and pushed individually under the repository owner's account) · **Repository:** https://github.com/AdilShamim8/Harness-Engineering · **Live site:** https://adilshamim8.github.io/Harness-Engineering/

All workflows (CI, links, browser, Pages deploy) completed **success** on the final commits; the live site serves the final content (spot-verified: nav groups, native roadmap links, 66.7% experiment rates, dataset/framework split).

## 1. What was already updated (before this session)

The 96-commit foundation: MiniHarness runtime (286-test suite), 15-module curriculum, 16 labs, 3 capstones, 4 dataset cards, offline experiment suite, 150-question interview bank, 200 flashcards, 34-page website with search, study mode, spaced repetition, 4 simulators, debug playground, trace explorer, research library, progress hub — with CI, browser suite and Pages deployment.

## 2. What was missing

- A route validator — 46 dead lesson-internal routes (`quiz.md`, `README.md`, `examples/*.py`) and `chapters/chapters/` doubled paths shipped to production.
- Dataset explorer: empty `Source` fields; evaluation *frameworks* mixed with *datasets*.
- Start Here linked lessons to GitHub instead of site-native lessons (a duplicated generator block overwrote the page).
- A machine-readable implementation status registry; PROGRESS/CHANGELOG carried stale claims ("7 pages", "search not implemented").
- Per-run duration measurement in experiments; a third realistic task shape.
- A verification log of actually-executed commands; a repeatable sources gate.
- Screenshots of the journeys; next-lesson discovery on lessons.

## 3. What was fixed during this session

| Fix | Commit |
| --- | --- |
| `chapters/chapters/` doubled paths (3 generator sites); route validator now hard-fails on dead routes and doubled segments (1386 links, 34 pages, all valid) | `42c759b` |
| Roadmap + Start Here lessons open website-native pages; lesson-internal links resolve to GitHub module views | `42c759b`, `19f3d8a` |
| Dataset Source links extracted from bare URLs with license notes; Harbor (framework) separated from datasets (3 + 1) | `42c759b` |
| Duplicated generator definition block removed (it silently overwrote `start.html` with stale links); lessons no longer render two `<h1>`s | `19f3d8a` |
| PROGRESS/CHANGELOG stale claims corrected; machine-readable registry `data/implementation-status.json` + generated `docs/IMPLEMENTATION-STATUS.md` | `8ec169e` |
| Grouped navigation (Learn / Build / Research / Interview), wider canvas with lesson reading measure, balanced typography, per-lesson concept SVGs, core-question intro, next-lesson discovery block | `5d2e02c`, `1ff8f34` |
| Experiment extended: SWE-bench-shaped `patch-apply` task (schema demonstration, honestly labeled synthetic), `duration_ms` per run, results regenerated | `d7acdea` |

## 4. What is independently verified (automated, at the final commits)

- `pytest` — **435 passed, 1 skipped** (opt-in container run; Docker absent here). Per-file counts in `docs/VERIFICATION-LOG.md`.
- `ruff check .` — clean; `derive_registry.py --check` — 19 counts match; `check_contrast.py` — all pairings WCAG 2.1 AA.
- `scripts/check_routes.py` — 1386 links, 34 pages, **ALL VALID**.
- `scripts/check_browser_suite.py` — **22/22** (4 widths, dark scheme, focus order, zero console errors).
- `scripts/check_website_behavior.py` — **15/15** interactive-feature checks.
- `scripts/check_journey.py` — **11/11** beginner-journey checks (homepage → start → lesson → experiment → knowledge check → progress; mobile included).
- `scripts/check_sources.py` — 8/8 source URLs live, **13/13 arXiv citations resolve to real papers**, JSONL snapshots valid.
- Deployment: Pages build success at `51917ef`; live site serves the final content.

## 5. What research experiments actually ran

- The corrected **Same Model, Different Harness** suite, re-executed 2026-12-16: 45 runs (5 configs × 3 task shapes × 3 trials), external evaluator scoring, false-completion detection **15/15**, honest+patch tasks **30/30** verified, per-run durations (median ≈1.0 ms), raw JSONL + summary regenerated. **Origin: synthetic, offline, deterministic mock** — a harness-method demonstration, labeled as such everywhere.
- The SWE-bench-shaped task demonstrates the *schema* on synthetic content — **not** a real SWE-bench subset (no paid API was used).
- NOT RUN: hosted-model pilot (needs credentials + approval; reproduction commands documented), container adapter (no Docker), Lighthouse (environment).

## 6. Before-and-after website screenshots

In `docs/screenshots/` (captured by `scripts/check_journey.py`): before → after is the design polish (`5d2e02c`: grouped nav, wider canvas) over the prior flat single-column layout. Desktop: `01-homepage-desktop.png` (new grouped-nav homepage), `02-start-here-desktop.png`, `03-lesson-desktop.png` (concept figure + core question), `04-experiment-desktop.png` (verification toggled to FAILED), `06-progress-desktop.png` (1 of 15 recorded). Mobile: `07`–`11` (homepage, Start Here, lesson, search overlay, flashcard rating UI). All non-blank, verified programmatically.

## 7. Remaining blockers

1. **Hosted-model benchmark pilot** — BLOCKED on paid API credentials and explicit approval; design and reproduction commands are in `experiments/README.md`.
2. **Lighthouse audit** — BLOCKED: not installable in this sandbox.
3. **Manual screen-reader audit** — not performed (automated coverage: contrast, focus order, keyboard operation).
4. **Container adapter run** — requires Docker (skipped test documents this).

## 8. Final priority checklist

1. Run the hosted-model pilot when credentials are approved (report cost per verified success honestly).
2. Add site-level quizzes (the only learning feature not yet on the site).
3. Expand dataset cards (GAIA, AgentBench, security suites) after verification.
4. Longitudinal re-verification cadence for the evidence registry (scheduled workflow exists).
5. Lighthouse performance baseline once installable.
6. Community feedback loop: good-first-issue triage.

**Standing honesty rules kept throughout:** no feature marked VERIFIED without an automated check at a named commit; synthetic vs real clearly separated; NOT RUN reported as NOT RUN; commit-pinned evidence for every completion claim.
