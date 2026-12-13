# Gap analysis — where the ecosystem falls short

Derived from [literature-review.md](literature-review.md) and [competitive-analysis.md](competitive-analysis.md). Each gap states the evidence, why it matters, and how this repository addresses it — or explicitly does not.

## Gap 1: Strong essays, thin hands-on material

**Evidence:** The three primary essays (OpenAI, Anthropic, Böckeler) are practice reports, not curricula. The largest course (walkinglabs, 27k stars) organizes around one product build.

**Why it matters:** Harness engineering is learned by building, breaking and measuring. Concepts like compaction or checkpoint recovery only become intuition when you implement them and watch them fail.

**Our answer:** MiniHarness (20 pluggable components), 16 labs each with a mandatory *Break* step, and a curriculum where every lesson's example runs offline.

## Gap 2: No controlled harness experiments available to learners

**Evidence:** Papers compare models; benchmarks compare agents. Public "same model, different harness" ablations are not packaged for reproduction — and results that exist (e.g., the OpenAI essay's productivity numbers) come with explicit non-generalization caveats.

**Why it matters:** The field's central claim — the harness, not the model, drives reliability — should be *checkable by a student*.

**Our answer:** The [Same Model, Different Harness](../experiments/) suite: five configurations (A–E) on identical deterministic tasks, repeated trials, raw results committed, methodology and threats to validity documented. Honest labeling: mock-model, offline — a demonstration of method, not a leaderboard.

## Gap 3: Security taught as awareness, not as defenses you can run

**Evidence:** Injection research is strong (StruQ, SecAlign, WebInject, task-tampering benchmarks — see SOURCES.md), but learner-facing material rarely ships runnable defenses. An empirical study also finds real agents are routinely over-privileged ([2606.20023](https://arxiv.org/abs/2606.20023)).

**Why it matters:** The default failure of agent deployment is trusting tool output and over-granting permissions.

**Our answer:** Module 08 + Lab 13 build instruction hierarchy, deny-by-default permissions, approval gates and injection fixtures (harmless, local). The threat model is a lab artifact, not a slide.

## Gap 4: Interview/career material does not exist for this niche

**Evidence:** No direct competitor provides interview preparation (competitive matrix). Yet adjacent roles (agent infrastructure, FDE, AI platform) increasingly list harness skills.

**Why it matters:** Learners need a bridge from concepts to employability — with honest provenance, since "real interview questions" are usually fabricated.

**Our answer:** A provenance-labeled bank (150+ items), 25 runnable challenges, 15 system-design cases, 10 take-homes, 10 mock interviews, 200 flashcards. Original questions are never attributed to companies.

## Gap 5: Long-running-agent patterns are documented but not scaffolded

**Evidence:** Anthropic's initializer-agent/feature-list/progress-log patterns ship as prose plus a quickstart; the walkinglabs course provides copy-ready templates.

**Why it matters:** These patterns need plumbing (state files, session routines, recovery) that beginners struggle to assemble from prose.

**Our answer:** Module 13 + Lab 10 + Capstone C: durable task inventory, progress records, resumability and completion criteria — as code in MiniHarness (checkpoint manager, session handoff), not just text.

## Gap 6: Terminology confusion across adjacent disciplines

**Evidence:** "Harness" collides with electrical wiring and classic test harnesses; prompt/context/harness/agent/eval engineering are used interchangeably in job posts and posts.

**Why it matters:** Learners waste time on the wrong search results; interviewees give muddled definitions.

**Our answer:** [terminology-map.md](terminology-map.md) gives precise boundaries and the wrong-sense disambiguation, mirrored in GLOSSARY.md and the website's glossary page.

## Gaps we acknowledge and do NOT close

| Gap | Why we don't close it |
| --- | --- |
| Multi-language curriculum (16-language templates à la walkinglabs) | Translation needs native reviewers per language; wrong to machine-dump. Marked as a contribution opportunity. |
| Hosted-model benchmark results | Requires paid API credentials; experiments are labeled NOT RUN with exact reproduction commands. |
| A leaderboard of third-party harnesses | Would require resources we don't have and invite apples-to-oranges scores; we teach the method instead. |
| Production SLA-grade runtime | MiniHarness is a *teaching* runtime; production hardening requirements are documented per component. |
