# Harness Engineering — Book-Driven Knowledge Integration: Final Report

**Mission:** transform the repository into an evidence-based, beginner-friendly learning platform using five O'Reilly books as technical references, without copyright violations and without fabricating inaccessible content.

**Baseline commit:** `ecd5a4e` (2026-12-16, all green: 435 tests) → **Final commit:** `1efb48d` — 15 commits this mission, each pushed individually to the repository owner's account. All CI/Pages workflows green; live site serves the final content.

## 1. Repository baseline

At `ecd5a4e`: 15-module curriculum, MiniHarness (286-test suite), 16 labs, 4 dataset cards, executed experiment suite, 150-question bank, 200 flashcards, 34-page website with search/study/simulators/progress, CI with browser suite. **Baseline audit was executed before any modification** — the full battery: 435 passed, 1 skipped; ruff clean; registry 19 counts matched; routes 1386/1386; contrast AA; browser 22/22; journey 11/11; sources verified.

## 2. Books and chapters actually accessed

**None of the five licensed books' text was accessed.** All five O'Reilly pages return 403 to this environment (datacenter IP; paywall), and no owner-provided notes or excerpts existed in the working environment. What WAS accessed, honestly and within terms of use:

- **Public catalog metadata** for all five books (titles, authors, ISBNs, publication dates) — verified real publications.
- **Public chapter titles**: book 1 (12 chapters) and book 2 (10 chapters) from the authors' own companion repository READMEs; book 3 (3 early-release titles) and book 5 (1 early-release title) from public O'Reilly pages; book 4 from the companion repo's public structure.
- **Public companion repositories inspected** (2026-12-16): Nicolepcx/harness_engineering, HandsOnLLM/An-Illustrated-Guide-To-AI-Agents, michaelalbada/BuildingApplicationsWithAIAgents — structure observed, cited, never copied (no LICENSE files; reference-only).

## 3. Sources that could not be accessed

All five books' **full text**: recorded as **SOURCE_UNAVAILABLE** in `research/books-registry.json` — with the reason (paywall + no credentials in environment) and the no-fabrication policy. Books 3 and 5 have no companion code repos either. Nothing about their contents beyond titles was claimed anywhere.

## 4. Verified knowledge extracted from each reference

Extracted as *topic-level concepts from verified TOCs*, cross-checked against the repo's verified primary sources (OpenAI essay, Anthropic post, Fowler article, 13 verified arXiv citations):

- **Book 1 (Harness Engineering, Koenigstein)** — TOC-verified topics: harness as substrate; skills/instructions/runtime scaffolding/trust boundaries; skill registries and controlled evolution; agent identity (durable boundary); action surface (tools/sandboxes/capability scoping); coordination as state (handoff failures); observability/traces/telemetry; harness optimization patterns; RL over the harness (frontier).
- **Book 2 (Illustrated Guide, Grootendorst & Alammar)** — TOC-verified topics: LLMs → reasoning → memory → tools → planning → evaluation → multi-agent → multimodal → coding agents (build-an-agent-from-scratch).
- **Book 3 (Agent Skills, Soares)** — 3 title-verified topics: foundations of skill design; designing for the context window; designing and building skills.
- **Book 4 (Building Applications, Albada)** — companion-structure-verified topics: multi-framework agent platform, evaluation harnesses (AI judge, batch, metrics), observability stack (Loki + OpenTelemetry/Tempo), scenario-driven testing.
- **Book 5 (Agentic Reliability Engineering, Jámbor)** — title/subtitle-verified: "systems that Think, Adapt, and Recover"; Ch 1 "The Shift to Agentic Engineering" — the SRE-for-agents framing.

## 5. Existing curriculum coverage (measured, not assumed)

Content scan of all 15 modules + labs + harness code (2026-12-16): 13 of 27 registered concepts were ALREADY_COVERED/VERIFIED (loops, memory, tools/MCP, planning, evaluation, multi-agent, tracing, cost monitoring, durable state, execution isolation...) — the books *overlap* the existing curriculum heavily, confirming alignment with the field. Zero concepts were INCORRECT.

## 6. Newly integrated concepts (the actual gaps)

Six MISSING high-priority concepts + nine NEEDS_IMPROVEMENT, all integrated and verified:

| Concept | Where | Commit |
| --- | --- | --- |
| Control plane vs execution plane | module-02 §4.2 | `37a8999` |
| Context isolation (three-context model) | module-03 §4.3 ext. | `13f14ba` |
| Skills: trust boundary, discovery/registry, composition, evolution | module-04 §4.5 | `a8dce06` |
| Action surface (verbs/nouns/quantities) | module-06 §4.1 ext. | `138dd8b` |
| Workflow as a state machine | module-07 §4.6 | `f692afe` |
| Actor chains + untrusted tool outputs + audit-trail properties | module-08 §4.5-4.7 | `8f2c837` |
| SLOs/error budgets/incident response + observability pipeline | module-10 §4.5-4.6 | `1d0fca0` |
| Handoff-layer failure framing | module-11 §4.3 ext. | `04dcd5f` |
| Learning-the-harness (open frontier, honestly) | module-14 §4.3 | `e133a91` |

Deliberately NOT integrated as technique: RL-over-harness (C-26) — recorded as an open problem with title-verified citations only.

## 7. Lessons improved

Nine lessons deepened (modules 02, 03, 04, 06, 07, 08, 10, 11, 14), each with the full first-principles sequence (problem → why → failure mode → mental model → internals → beginner implementation → break step → independent verification → production trade-offs), 20 new quiz questions with answer keys, mermaid diagrams for each new concept, and cross-module links. Course structure unchanged — no curriculum inflation (mission constraint honored).

## 8. Original visualizations created

- Mermaid diagrams: control plane courtroom/workshop; three-context isolation model; action-surface triad; workflow state machine (stateDiagram-v2); actor-chain delegation; observability pipeline; skills trust-gate flow.
- Three new interactive simulators (functionally browser-verified, zero console errors): **skill registry** (metadata-map vs eager cost, provenance badges, poisoned third-party skill loads delimited-untrusted), **workflow state machine** (illegal transitions structurally disabled, checkpoint/crash/resume drill), **SLO/error-budget calculator** (real 45-run data; the break-even lesson: 66% within budget, 67% exhausted by floating point).
- Six committed screenshots of the simulators (desktop + mobile each).

## 9. Labs implemented or improved

Three new labs (all offline, deterministic, no paid APIs), each with objective/prerequisites/diagram/starter/tasks/expected/break-step/verification/tests/reference-solution/limitations:

- **Lab 17 — reusable agent skills** (7 tests): registry with progressive disclosure, trust gate, poisoned-skill fixture (harmless, labeled), composition with permission union at composition time. `caf555c`
- **Lab 18 — workflow state machine** (7 tests): data-driven transition table, illegal transitions raise loudly, checkpoint/resume through the harness CheckpointManager, crash-resume equivalence, stuck-state detector. `578c400`
- **Lab 19 — SLOs and error budgets** (7 tests): every number computed from the repo's real executed experiment data (45 runs); verified-success rate, false-completion rate, p95 latency, cost-per-success with the undefined case, budget arithmetic incl. the 100%-target break. `08a72db`

## 10. Bugs discovered and fixed

- Registry-gate catches (worked as designed): stale experiments page after re-run (fixed by regenerating; `51917e0` in the earlier session); lab counts 16→19 enforced (derive_registry).
- SLO simulator break-even error found by functional testing: claimed "67% covers" but `(1-0.67)×45=14.85<15` — fixed the default to 66 and made the floating-point edge *the lesson* (honest math, better teaching).
- Lab 17's initial 10x map-vs-eager ratio was unrealizable with small fixtures → honest 4x bound + fixture growth; poisoned-instruction newline wrap → normalized-whitespace comparison.
- Lab 18's stuck-detector initially treated "failed" as terminal-by-design, hiding the break step's point → semantics made relative to the running table.

## 11. Tests executed and actual results

- `pytest` — **456 passed, 1 skipped** (the opt-in container test; Docker unavailable).
- `ruff check .` — clean.
- `derive_registry.py --check` — 19 counts match canonical files.
- `check_contrast.py` — all pairings WCAG 2.1 AA.
- `check_routes.py` — **1553 links across 37 pages, ALL VALID**.
- `check_browser_suite.py` — ALL PASS (25 pages × 4 widths, dark scheme, focus order, zero console errors).
- `check_website_behavior.py` — 15/15. `check_journey.py` — 11/11 beginner-journey checks.
- `check_sources.py` — 8/8 URLs live, **13/13 arXiv citations resolve to real papers**, JSONL valid.
- GitHub Actions — CI, links, browser and Pages all `success` on the final commits.

## 12. Research experiments executed

The Same Model, Different Harness suite was preserved (unchanged raw data: 45 runs). No new paid-API experiments were run (no credentials — by standing rule, NOT RUN, reproduction commands documented). The SLO lab and simulator compute their numbers from the existing executed data. Implementation references pinned to observed SHAs (Codex, Claude Code, OpenHands, LangGraph, Agents SDK) — `research/implementation-refs.json`.

## 13. Website improvements and screenshots

37 pages (was 34): three new simulator pages, all in the Build nav group + simulator hub; lab counts and interview counts corrected everywhere; lessons re-rendered with the deepened content. Screenshots: 10 journey screenshots (homepage → start → lesson → experiment → progress, desktop + mobile) + 6 simulator screenshots, all committed under `docs/screenshots/`, all verified non-blank.

## 14. Remaining limitations and blockers

1. The five books' licensed text remains inaccessible from this environment — concepts were integrated from title-level corroboration + primary-source cross-checks, never book content. If the owner supplies excerpts, deeper integration is possible.
2. Hosted-model benchmark pilot — NOT RUN (paid API credentials + approval required).
3. Lighthouse audit — blocked (not installable here). Manual screen-reader audit — not performed.
4. Lab 17's selection quality (choosing the right skill) is scripted, not model-driven — a real-model eval would need the hosted pilot.

## 15. Next implementation priorities

1. Run the hosted-model pilot under approved credentials; report cost-per-verified-success honestly.
2. Site-level quizzes (the only learning feature not yet on the site).
3. Extend lab 17 with skill versioning/pinning + a lockfile (feeding the Lab 16 regression gate).
4. Add stuck-state detection alarms to the workflow simulator (Module 10 wiring is documented, not interactive).
5. Re-pin implementation references before citing changed behavior.

**Standing honesty rules, kept throughout:** no book content accessed or reproduced; TOC-level citations state that the content was not accessed; no concept fabricated; no feature marked VERIFIED without automated-check evidence at a named commit; every commit pushed individually under the repository owner's account; counts corrected everywhere a number changed.

**Security reminder:** the GitHub token was again pasted in plaintext in the conversation — used only for pushes, never printed or committed, but should be revoked and rotated on GitHub.
