# Audit — Harness Engineering

**Date:** 2026-12-14 · **Scope:** whole repository (runtime, content, experiments, website, CI) · **Method:** read every governing document and runtime module, ran the test suite and site build, drove the site in headless Chromium at four viewport widths, and reproduced each defect with an executable check before recording it.

Reproduce the defects below at any time:

```bash
python scripts/dev/reproduce_audit_defects.py   # prints REPRODUCED / NOT REPRODUCED per defect
```

A defect listed here is fixed when its line flips to `NOT REPRODUCED` and a regression test under `tests/` pins the corrected behavior.

## 1. Existing strengths (keep)

- **Runtime discipline.** MiniHarness is standard-library only, offline and deterministic; 283 tests pass in about 1.6 seconds with no network.
- **Sound core decisions.** Event-sourced state (ADR-003), deny-by-default policy design (ADR-004), one content registry (ADR-006) and mandatory `NOT RUN` labels (ADR-010) are the right foundations; the defects below are failures to *enforce* them, not flaws in the decisions.
- **Consistent curriculum.** All 15 lessons follow the same 16-section format, and `tests/test_links.py` fails the build if a section goes missing.
- **Honest labeling.** Interview items carry provenance labels; the hosted-model experiment is marked `NOT RUN` with a reproduction command.
- **Evidence base.** The source registry is schema-validated (36 repository records, 49 paper records).
- **Website baseline.** The static site builds to 7 pages with no horizontal overflow at 375, 768, 1280 and 1440 px and no browser console errors.

## 2. Confirmed defects

All rows were reproduced on the audit date unless marked otherwise. Status
below reflects the Phase-1 fixes; `scripts/dev/reproduce_audit_defects.py`
prints `NOT REPRODUCED` for every fixed row.

| ID | Where | Defect | Evidence | Priority | Status |
| --- | --- | --- | --- | --- | --- |
| D1 | `harness/agent.py` (`_loop`) | The permission gate runs only when a policy is passed. With the default constructor a harness executes any tool the model names, including destructive ones. | `policy=None`; `delete_file` ran with no rule | P0 | fixed |
| D2 | `harness/retry.py` (`with_timeout`) | The timeout API ignores its deadline and simply calls the function. | 0.05 s limit, returned after 0.40 s, no exception | P0 | fixed |
| D3 | `harness/evalrun.py` | `reliability` is a 0/1 stub rather than the fraction of tasks passing every trial; cost per success is `0.0` when nothing succeeds; success rate is `0.0` for an empty run. | 1 failed trial of 6 gives reliability 0.0 | P0 | fixed |
| D4 | `harness/checkpoints.py`, `agent.py` (`resume`) | A checkpoint stores context only. The task specification, acceptance criteria, remaining turn budget, pending operation and event offset are lost, so a resumed run is never verified and can repeat side effects. | No spec field; verification is `None` after resume | P0 | fixed |
| D5 | `harness/checkpoints.py` (`save`/`load`) | `checkpoint_id` is used directly as a file name. | `../escaped` wrote a file outside the checkpoint directory | P1 | fixed |
| D6 | `experiments/run_experiments.py` | Every configuration's factory is bound to `tasks[0]`, so the "lazy" task never ran the lazy script. The committed results average 3.00 turns for every configuration, which is the three-step honest script. | Per-task scripts exist but are never selected | P0 | fixed |
| D7 | `experiments/run_experiments.py` | Configuration A is evaluated without criteria and B–E with criteria, so agent-reported completion is compared against verified success. | Report's own "criteria identity" threat | P0 | fixed |
| D8 | `harness/cli.py`, capstone A, `experiments/`, Module 08 example, Lab 13 | `AutoApprove()` approves every request, combined with a destructive tool on an `ask` rule. | `delete_file` / `send_email` gated by "ask" then auto-approved | P1 | fixed |
| D9 | `harness/sandbox.py` | Writes are not atomic; the file listing follows symlinks; there are no size limits; `destroy()` removes any root it is given. | Code reading | P1 | fixed |
| D10 | `harness/sandbox.py` | A sandbox that creates its own temporary directory leaks it unless the caller calls `destroy()`. | 196 stale directories on the audit machine | P2 | fixed |
| D11 | `harness/permissions.py` | Rule patterns are documented as glob style but implemented as regular expressions; a rule constraint or approval interface that raises crashes the whole run. | Code reading | P1 | fixed |
| D12 | `harness/providers.py` | The hosted adapter sends no authorization header, so it cannot authenticate to any real API; its timeout is fixed at 60 s. | Code reading | P2 | fixed |
| D13 | `harness/state.py` (`derive_state`) | Reads an `ok` flag from `tool_call` events, which never carry it; the value is always `None`. | Code reading | P2 | fixed |
| D14 | `harness/accounting.py` | Cost per success returns `0.0` when there are no successes. | Covered by an existing test that asserts the wrong value | P2 | fixed |
| D15 | `AGENTS.md`, `docs/ARCHITECTURE.md`, `CHANGELOG.md` | Reference a `benchmarks/` directory that does not exist; the website architecture section describes search, a theme toggle and quizzes that are not implemented. | `ls benchmarks` fails | P2 | open (website part: pending site rebuild) |
| D16 | `harness/cli.py` (`run --task`) | Ignores the task text (the model is scripted) without saying so. | Code reading | P2 | fixed |

## 3. Architectural limitations

1. **The website does not render the handbook.** Lessons link out to GitHub; the site has no Markdown pipeline, no table of contents and no lesson navigation.
2. **Content metadata stops at modules.** Labs, interview questions, research sources, datasets and case studies have no registry, so page counts are typed by hand in the generator and can drift.
3. **Acceptance criteria are opaque callables**, which blocks durable recovery (D4) and any serialization of a task.
4. **Evaluation has one notion of success.** The runner reports the harness's own claim and has no external evaluator, so ablations cannot be compared fairly (D7).
5. **Deployment is not gated.** The Pages workflow uploads the committed `website/` directory without rebuilding it from content or running a single check.
6. **CI is narrower than the repository.** Lint covers four directories, and there is no type checking, website validation or browser test.

## 4. Security risks

Ranked by blast radius. None is exploitable from the website: the simulators execute no user input.

1. **D1** — unrestricted tool execution under the default configuration.
2. **D8** — automatic approval of destructive actions in shipped examples that learners copy.
3. **D9** — path handling and cleanup in the workspace adapter; the adapter is documented honestly as *not* a security boundary, and that documentation must stay.
4. **D5** — file write outside the intended directory via a crafted identifier.
5. **D11** — policy crashes (availability), and pattern semantics that differ from the documentation.
6. **Local only, not committed:** the audit machine's git remote URL embeds a credential. It is absent from the repository history; a credential helper is the safer setup.

## 5. Educational gaps

- **Lessons cannot be read on the website**, which sends learners to GitHub for every module.
- **Five learning paths exist** (beginner, backend, AI/ML, forward-deployed, research); AI infrastructure engineers and interview candidates have none.
- **No progress tracking** of any kind.
- **Flashcards only flip.** There is no scheduling, review history or due list.
- **The question bank is a flat document** with no filters, hidden answers, bookmarking or timed practice.
- **The flagship experiment taught the wrong mechanism** (D6, fixed in Phase 1f): the report explained a lazy agent that the code never ran; the runner now binds each task's script and regenerates the committed results.
- **Advanced topics are thin.** Number of lessons (of 15) mentioning each: event streaming 1, tool-protocol compatibility 0, evaluation calibration 1, harness optimization 1, multi-agent coordination 2, multi-tenant isolation 2, MCP lifecycle 2.

## 6. Website usability problems

- Seven pages, all hand-written summaries; no handbook, search, theme selector, table of contents, breadcrumbs or previous/next navigation.
- The roadmap is four plain tables with no visual dependencies.
- Interview prep and research are link lists; there is no dataset explorer.
- Counts on the pages are typed into the generator rather than derived from files.

## 7. Missing evidence

- Hosted-model experiment: `NOT RUN` (correctly labeled; needs paid credentials).
- Public-benchmark pilot: `NOT RUN`.
- Lighthouse has never been run on the site.
- No type-checking evidence for the runtime.
- The evidence registry was last retrieved 2026-12-13 and covers 9 foundational sources; the emerging topics in the mission brief are not yet represented.

## 8. Prioritized improvements

| Priority | Work | Phases |
| --- | --- | --- |
| P0 | Deny-by-default loop, scoped approvals, real timeout semantics, durable recovery, correct metrics, fair external evaluation, regenerate experiment results | 1, 11 (first slice) |
| P1 | Content registry and derived counts; handbook rendering; homepage redesign; search; theme selector | 2–6 |
| P2 | Learning paths and progress; simulators; interview study mode; spaced repetition; research and dataset explorers | 7–10 |
| P3 | Curriculum depth, README, CI gates and browser tests, visual verification | 12–15 |

## 9. Acceptance criteria

Each criterion names the check that proves it.

| Criterion | Verified by |
| --- | --- |
| Valuable content preserved | `pytest` (link and structure tests) and registry consistency |
| Runtime defects fixed | `scripts/dev/reproduce_audit_defects.py` prints `NOT REPRODUCED` for D1–D14, D16 (D15's website part remains until the site is rebuilt) |
| Offline MiniHarness works | `python -m harness.cli demo` exits 0 |
| Pages render from canonical content | `tests/test_website.py`: counts equal what is on disk |
| Navigation and search work | browser smoke test |
| Light, dark and system themes work | browser smoke test with theme switching |
| Responsive and clean | overflow check at 375, 768, 1280, 1440 px |
| Lessons readable on site | handbook page per module, rendered from `chapters/` |
| Progress tracking works | browser test: complete a lesson, reload, restore |
| Interview and flashcard features work | browser tests |
| Benchmark results evidence-based | results regenerated by the runner and matching `raw.jsonl` |
| Content counts derived | consistency test |
| Research claims referenced | registry validation |
| GitHub Pages paths work | live URL check after deploy |
| Tests pass | CI |
| No secrets exposed | secret scan in CI |
| Limitations documented | `PROGRESS.md`, this file |
