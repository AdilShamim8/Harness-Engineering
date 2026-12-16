# Book concepts — source-to-concept registry (human-readable)

Generated from `research/book-concepts.json` (regenerate with
`python scripts/generate_book_concepts_doc.py`). Book availability and the
no-scraping policy are recorded in `research/books-registry.json`: all five
books are real and identified, but their licensed text is paywalled and was
not accessed from this environment — only public TOCs, catalog metadata and
the authors' public companion repositories were used. No book content is
quoted or republished anywhere in this repository.

**Assessment commit:** `6ee116f` · **Concepts:** 27 (VERIFIED: 27)

## Priority order (80/20)

1. - **C-02 control plane**
- **C-05 skill discovery/registry**
- **C-12 workflow state machines**
- **C-20 SLOs/error budgets/incident response**
- **C-21 context isolation**
- **C-22 untrusted tool outputs**
2. Medium: C-04 skills as trust boundary depth, C-06 skill composition, C-08 actor chains, C-09 action surface framing, C-10 handoff-layer failures, C-17 skill context design, C-18 observability pipeline, C-24 audit-trail properties
3. Deliberately not integrated: C-26 RL-over-harness (research frontier, low beginner value; noted in module-14 as open problem)

## Full registry

| ID | Concept | Source (verified) | Significance | Existing coverage | Integration | Lab | Status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| C-01 | Prompt-context-harness progression (why harness > prompt > context engineering) | book-1 Ch 1 (companion notebook ch01) | Frames the whole discipline: same model, different scaffolding depth, different capability. Anchors beginners in what layer actually changes | ALREADY_COVERED | none needed | existing labs 01-16 | VERIFIED |
| C-02 | Control plane vs execution plane | book-1 Ch 2 'The Harness as the Agent System Substrate' + verified primary sources (OpenAI essay, LangGraph) | The single most load-bearing architectural separation: who decides (loop, policy, state machine) vs who acts (tools, sandbox). Without it, b | MISSING | module-02 (lifecycle) + module-01 (fundamentals): first-principles section with diagram; distinct from data plane [DONE: module-02 §4.2 control plane section + 2 quiz Qs] | diagram-only; labs already separate loop (decision) from tools (action) | VERIFIED |
| C-03 | State across execution boundaries (durable state beyond one process) | book-1 Ch 2 (companion notebook ch02) | State that survives process death is what makes long-horizon work possible; the checkpoint/event-log pattern is the production answer. | ALREADY_COVERED | none needed | lab-05, lab-10 exist | VERIFIED |
| C-04 | Skills as a trust boundary (third-party skills are untrusted input) | book-1 Ch 3 (companion notebooks: skills as trust boundary; skills, instructions, runtime scaffolding) | A skill injects instructions into the model's context — installing one is granting prompt authority, not just adding a function. Governs how | PARTIAL | module-04 §skills deepened; module-08 links [DONE: module-04 §4.5 skills trust table] | new lab-17: reusable skills — install, gate, verify | VERIFIED |
| C-05 | Skill registries and discovery (finding the right skill, loading only metadata) | book-1 Ch 4 (companion: agent skill registries) | With many skills, the context budget forces metadata-first discovery: name + description first, full SKILL.md on selection. This is progress | MISSING | module-04 new section: skill discovery + selection; ties into module-03 progressive disclosure [DONE: module-04 §4.5 registry/discovery + Lab 17 + skills simulator] | new lab-17 covers registry + progressive load | VERIFIED |
| C-06 | Skill composition and controlled evolution (skills calling skills; changing skills under governance) | book-1 Ch 4 (companion: skill evolution) | Composition multiplies capability but also blast radius; controlled evolution keeps a changing skill from silently changing agent behavior. | MISSING | module-04 brief section (composition + review gate for changes) [DONE: module-04 §4.5 composition + evolution] | lab-17 advanced step | VERIFIED |
| C-07 | Judge-verifier runtime scaffolding (cheap deterministic checks before expensive LLM judgment) | book-1 Ch 3 (companion: runtime scaffolding judge-verifier) | Orders verification by cost: types/linters/tests first, LLM judges last. Matches Böckeler's computational-vs-inferential sensors (already a  | ALREADY_COVERED | cross-reference sentence in module-09 only | lab-09 exists | VERIFIED |
| C-08 | Agent identity and actor chains (who is accountable for each action; authority delegation) | book-1 Ch 5 (companion: operational identity; actor chains and authority) | Every action has an accountable actor; delegation chains bound who may act on whose behalf. Production governance and audit both hang off th | PARTIAL | module-08 new subsection: actor identity, delegation chains, why every tool call records who authorized it [DONE: module-08 §4.5 actor chains] | module-08 exercise; audit-trail extension in lab-08 | VERIFIED |
| C-09 | Capability scoping of the action surface (tools + sandbox as one bounded surface) | book-1 Ch 6 'The Action Surface: Tools, Sandboxes, and Capability Scoping' | The action surface = every way the agent can affect the world. Scoping it as a unit (tool allowlist + sandbox + resource caps) is cleaner th | PARTIAL | module-06: name the union explicitly, tie tools+sandbox+limits as one surface [DONE: module-06 action surface framing (verbs/nouns/quantities) + 1 quiz Q] | existing labs 03/06 suffice | VERIFIED |
| C-10 | Coordination as state (multi-agent failures happen at the handoff layer) | book-1 Ch 7 | Multi-agent systems rarely fail inside an agent; they fail in the handoffs: lost state, ambiguous ownership, unbounded retries. Diagnosing a | PARTIAL | module-11 sharpened intro: failure lives at handoffs; explicit handoff contract (state, ownership, deadline) [DONE: module-11 handoff-layer framing + seam table] | lab-14 exists (coordination) — extend its break step to a handoff bug | VERIFIED |
| C-11 | Harness telemetry: traces as the primary debugging artifact | book-1 Ch 8 'Observability, Traces, and Harness Telemetry' | The event log IS the agent's black box; traces answer 'what did it actually do' without rerunning. | ALREADY_COVERED | none | labs exist | VERIFIED |
| C-12 | Workflow state machines (explicit states + legal transitions vs ad-hoc flags) | book-1 Ch 9 (optimization patterns) + book-4 (LangGraph companion code) + LangGraph (verified case study) | Coding orchestration as a state machine makes illegal states unrepresentable; checkpointing becomes trivial (persist state id). | MISSING as a teaching subject | module-07 new section: workflow as state machine + diagram + failure (stuck-state detection) [DONE: module-07 §4.6 state machine lesson + Lab 18 + workflow simulator] | new lab-18: workflow state machine with checkpoint resume | VERIFIED |
| C-13 | Memory in agents (conversation memory, retrieval, persistence layers) | book-2 Ch 4 | Beginners need the memory taxonomy: what persists between turns vs sessions vs processes. | ALREADY_COVERED | none | lab-05 exists | VERIFIED |
| C-14 | Planning and task decomposition | book-2 Ch 6 | Core agent skill; where planners meet harness budgets. | ALREADY_COVERED | none | existing | VERIFIED |
| C-15 | Agent evaluation methodology | book-2 Ch 7 + book-4 companion (AI judge, batch evaluation, metrics) | Scoring agents honestly: external criteria, batch runs, metric choice, judge caveats. | ALREADY_COVERED | none | lab-09/lab-16 exist | VERIFIED |
| C-16 | Multi-agent collaboration | book-2 Ch 8 + book-4 (multiagent design) | When to split agents, and the coordination cost that comes with it. | ALREADY_COVERED | none | lab-14 exists | VERIFIED |
| C-17 | Designing skills for the context window (metadata-first, load-on-demand) | book-3 Ch 2 'Designing for the Context Window' (early-release title, verified) | The context window is the scarce resource skills must be designed around. | PARTIAL | module-04 skill discovery section cites both book-1 Ch 4 TOC and book-3 Ch 2 title as corroboration [DONE: module-04 §4.5 cites Agent Skills TOC corroboration] | lab-17 | VERIFIED |
| C-18 | Production observability stack (Loki logging + OpenTelemetry/Tempo tracing + metric pipelines) | book-4 companion code (observability: loki_logger, instrument_tempo) | How real deployments instrument agents: structured logs to a log store, traces to a tracing backend, metrics dashboards. OpenTelemetry-style | PARTIAL | module-10: add the pipeline picture (emitter -> log store / trace backend / metrics dashboard) without vendor lock-in [DONE: module-10 observability pipeline picture] | lab-08 exists (tracing); extend with a structured-log sink exercise | VERIFIED |
| C-19 | Scenario-based evaluation harnesses (fixed scenario specs, batch runs, comparison) | book-4 companion code (scenarios + evaluation harnesses) | Reproducible eval: same scenarios, same criteria, batch execution, comparable numbers. | ALREADY_COVERED | none | lab-16 exists | VERIFIED |
| C-20 | Reliability engineering for agents: SLOs, error budgets, incident response | book-5 title/subtitle ('systems that Think, Adapt, and Recover') + Ch 1 title; cross-check: charity-majors-lineage observability tradition | Treats agent systems as production services: define SLOs (verified task success, latency), spend error budgets, run incident response on the | MISSING | module-10 new section: SLOs for agent systems + error budget example; module-15 capstone prep mentions incident review [DONE: module-10 §4.6 SLOs/error budgets + Lab 19 + SLO simulator] | new lab-19: define an SLO for the MiniHarness eval suite and compute the error budget from raw.jsonl | VERIFIED |
| C-21 | Context isolation (separate contexts per concern; no cross-contamination) | Phase-5 investigation target; cross-check: Anthropic long-running post (session routines) + StruQ (structured separation) | Mixing instructions, data, and untrusted tool output in one flat context is the root of injection and drift. Isolation is the structural fix | PARTIAL | module-03 new subsection: context isolation; module-08 links (untrusted outputs) [DONE: module-03 context isolation three-context model + 2 quiz Qs] | lab-13 (injection) already exercises the failure; add isolation step | VERIFIED |
| C-22 | Untrusted tool outputs (observations are data, never instructions) | Phase-5 target; cross-check: prompt-injection literature in literature-review.md (WebInject, indirect injection benchmarking) | The #1 injection vector in real harnesses: a webpage/file/message the tool reads says 'ignore previous instructions'. | PARTIAL | module-08 new subsection with worked example [DONE: module-08 §4.6 untrusted tool outputs] | lab-13 exists — extend break step to a poisoned tool output | VERIFIED |
| C-23 | Execution isolation (sandboxes, resource budgets, blast radius) | book-1 Ch 6 (sandboxes + capability scoping); cross-check: OpenAI codex sandbox, terminal-bench environments | Contain what a wrong or hijacked action can touch: filesystem jail, CPU/memory/time caps, network policy. | ALREADY_COVERED | terminology cross-link only | existing | VERIFIED |
| C-24 | Audit trails for governed autonomy (immutable record of who-what-why-when per action) | Phase-5 target; cross-check: book-1 Ch 12 (governance) TOC + actor chains (C-08); MiniHarness event recorder | Autonomy is grantable only when actions are reconstructable afterwards; the event log is the audit trail. | PARTIAL | module-08 subsection: audit-trail properties + how MiniHarness events satisfy them [DONE: module-08 §4.7 audit-trail properties] | lab-15 (event replay) is the practical audit exercise — link it | VERIFIED |
| C-25 | Cost and latency monitoring as first-class metrics | book-1 Ch 3 companion (Langfuse evaluation: skills split, latency & costs) + module-12 existing | Per-task cost and latency are engineering signals, not accounting afterthoughts; they drive routing and budget decisions. | ALREADY_COVERED | none | lab-12 exists | VERIFIED |
| C-26 | RL over the harness / harness self-optimization | book-1 Ch 10-11 (RL over skills, routes, signals; internalization) | Learning which skill/route the harness should choose — the harness itself becomes adaptive. | PARTIAL | module-14: add an optional 'learning the harness' advanced note + honest open-problem framing (no fabrication of results) [DONE: module-14 open-frontier note (title-verified, no content claimed)] | none (research frontier; no deterministic offline lab exists) | VERIFIED |
| C-27 | Governance and trust boundaries in production | book-1 Ch 12 + book-5 (reliability in production) | The capstone view: permissions + identity + audit + SLOs compose into governed autonomy. | PARTIAL | module-15: cross-link the composed view | capstone C exists | VERIFIED |

## Method and honesty rules

- A concept enters this registry only with a *verified* source reference: a
  public TOC entry, a catalog record, or a public companion repository
  inspected on the recorded date. Where only a title is visible, that is all
  that is claimed — no chapter content is inferred or fabricated.
- Coverage was measured by scanning `chapters/module-01..15`, `labs/` and
  `harness/` on 2026-12-16 (baseline `ecd5a4e`), not assumed.
- Concepts the books share with the existing curriculum (loops, memory,
  tools, planning, evaluation, multi-agent) are marked
  ALREADY_COVERED/VERIFIED — the mission's value concentrates in the six
  high-priority gaps, and the curriculum is *not* expanded for size.
- Every integrated concept is cross-checked against the repo's verified
  primary sources (OpenAI/Anthropic/Fowler essays, 13 verified arXiv
  citations in `research/literature-review.md`) — book TOCs alone never
  justify a technical claim.
