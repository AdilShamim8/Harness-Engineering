# Question bank — 166 questions, 15 categories

Provenance: **ORIGINAL PRACTICE QUESTION** (`ORIG`) unless marked `DERIVED` (derived from public job requirements — see [README](README.md)). Difficulty: E = easy, M = medium, H = hard. Answers are keys, not scripts — expand with the five-part structure.

## Category 1 — Fundamentals (Module 01)

1. Define model, agent and harness, and state the formula that separates what you buy from what you build. (E, ORIG) — *Model: context→tokens function; agent: model + acting loop; harness: everything except the model. Agent = Model + Harness (Böckeler).*
2. Why doesn't 90% per-call quality aggregate to reliable multi-step task completion? (M, ORIG) — *Compounding: 0.9⁴⁰ ≈ 1.5% if nothing catches bad steps; harness subsystems catch and recover.*
3. Name the five harness subsystems and one failure each prevents. (E, ORIG) — *Instructions, State, Verification, Scope, Lifecycle (see Module 01 §4.3).*
4. Your coding agent deleted a failing test to make the suite green. Which subsystem was missing, and what is the fix pattern? (M, ORIG) — *Verification; artifact-checked acceptance criteria the agent cannot weaken.*
5. Explain agent legibility and the right size for AGENTS.md. (M, ORIG) — *What the agent cannot access in context effectively doesn't exist; AGENTS.md is a ~100-line map with progressive disclosure elsewhere (OpenAI essay).*
6. Guides vs. sensors — define and give one of each. (E, ORIG) — *Feedforward steering (specs, AGENTS.md) vs. feedback checking (tests, linters, judges) — Böckeler's frame.*
7. How would you answer an exec who says "wait for the next model release instead of building a harness"? (H, ORIG) — *Compounding math, durable model-agnostic investment, stronger models raise the value of trustworthy harness (bigger blast radius).*
8. Distinguish prompt, context, harness and agent engineering in one sentence each. (E, ORIG) — *One input / one call's contents / the whole runtime / the complete system (terminology map).*
9. Name two wrong-sense "harnesses" and why an AI agent harness differs from a classic test harness. (M, ORIG) — *Electrical wiring; test scaffolding. Agent harnesses also own context, permissions, state for stochastic goal-directed execution.*
10. Give one documented example where harness work paid off, with its mechanism and caveat. (H, ORIG) — *OpenAI agent-first build (linters-as-guides, review loops) with their own "should not be assumed to generalize" caveat; or Anthropic's initializer/inventory pattern.*

## Category 2 — Agent loops and lifecycle (Module 02)

11. Walk through one agent turn, naming where permission and budget checks happen. (E, ORIG) — *Assemble context → model call → parse calls → permission gate per call → execute with retry → observation → events → turn budget → final answer → verification.*
12. What are the four budgets and the runaway each prevents? (E, ORIG) — *Turn (infinite loop), token (context explosion), tool (ping-pong), time (slow-forever).*
13. Rank for safely stopping a runaway: hard kill, cooperative cancellation, context exhaustion. (M, ORIG) — *Cooperative > kill > exhaustion (never acceptable: dies of memory failure, nothing learned).*
14. Why must terminal states be explicit (completed / verified / failed / interrupted)? (M, ORIG) — *You cannot count what you cannot name; ambiguous states destroy reliability measurement and routing.*
15. Diagnose: 10 identical `tool_call` events with error observations. Name the pathology and two fixes. (M, ORIG) — *Ping-pong loop; dedup by argument-set with escalation + actionable error text.*
16. Why is budget exhaustion a finding, not an error? (E, ORIG) — *It routes to better decomposition, more context, or human escalation; it means the task didn't fit the configured shape.*
17. Why does MiniHarness stay synchronous while production agents go async? (H, ORIG) — *Determinism/testability first: byte-identical traces; async adds scheduling nondeterminism (Module 11).*
18. What must happen for a permission denial to change behavior rather than act as a speed bump? (M, ORIG) — *The observation must redirect (allowed alternative) or repeated denials escalate.*
19. "The model produced a string that looked like JSON" — where is this fixed and how? (M, ORIG) — *At the boundary: structured tool calls + schema validation pre-execution (Module 04).*
20. Your agent's turn budget is hit mid-implementation with no partial state saved. What two mechanisms were missing? (M, ORIG) — *Checkpoints before risky ops + interruption as a first-class state with resume (Module 05).*
20a. Define the control plane and the execution plane of a harness, and name what belongs to each. (E, ORIG) — *Control: loop, permission policy, state/budgets, verification (decides). Execution: tools, sandbox, workspace, external systems (acts). The gate between them is the only decision-to-effect path.*
20b. A tool body embeds its own retry policy. Which plane leaked into which, and what breaks? (H, ORIG) — *A control-plane decision (retry) leaked into execution; policy silently travels with the tool across harnesses, decisions become untestable in isolation, and recovery cannot find the policy. Fix: the retry gauntlet lives in the control plane; tools only report observations.*
20c. Why does the control-plane/execution-plane split make least privilege architectural rather than behavioral? (M, ORIG) — *An action not under a policy is unreachable by construction — the only path from decision to effect crosses the permission gate, so no vigilance is required.*

## Category 3 — Context and specifications (Module 03)

21. What three jobs does a task specification perform? (E, ORIG) — *Goal+constraints; repository knowledge pointers; machine-checkable acceptance criteria.*
22. What rule makes Anthropic's feature list a contract rather than a wish list? (M, ORIG) — *Agent may only flip `passes` false→true; entries are immutable to the agent.*
23. Write acceptance criteria for "refactor the export module without breaking the public API." (H, ORIG) — *Artifact predicates: API symbol diff empty, test suite passes, diff touches only export paths (Module 03 interview-prep Q6).*
24. Rank for one fact in 40k tokens: paste-all, search tool, pre-summarize. Why? (M, ORIG) — *Search (task-shaped) > paste (noise/cost) > pre-summarize (lossy, blind to task).*
25. Explain the instruction hierarchy and where a fetched web page sits. (E, ORIG) — *System > repo files > user input > tool/web/file content (untrusted); pages are data, never commands.*
26. Why can compaction cause repeated tool calls, and what is the fix? (H, ORIG) — *Dropped observations erase the model's memory of past calls; keep an action ledger compaction never drops, or dedupe calls by arguments.*
27. What is compaction laundering? (M, ORIG) — *Summarizing untrusted content and losing the untrusted marking; summaries must stay marked.*
28. AGENTS.md: 100 lines or 1,000? Argue both, pick one. (M, ORIG) — *~100-line map + docs tree (cost per call, navigability); 1,000 only for small models/no retrieval (Module 03 Q7).*
29. What context does a fresh session need to continue long work — and not need? (H, ORIG) — *Inventory, progress record, next step, repo map; NOT the raw history.*
30. What are the context budget regions in MiniHarness and what does region isolation buy? (M, ORIG) — *System/history/tool-results/scratch; a giant tool result truncates its region without evicting system or recent history.*
30a. Context isolation vs. instruction precedence: what does isolation prevent that precedence cannot? (M, ORIG) — *Precedence resolves conflicts between contents; isolation prevents untrusted text from ever taking the FORM of an instruction (separate channels/roles, delimited observations). A forgery in a flat stream must be out-argued every turn; in the observation channel it is structurally never command-shaped.*
30b. Name the three contexts of the isolation model and the trust level of each. (E, ORIG) — *Instructions (trusted: system prompt, AGENTS.md, task spec), task data (known provenance: user files, retrieved docs), observations (untrusted: tool output, pages read, runtime file contents).***

## Category 4 — Tools and MCP (Module 04)

31. Name the five parts of the tool contract. (E, ORIG) — *Name+description, typed input schema, handler, idempotent flag, risky flag.*
32. Why do typed schemas make agents more reliable, not just safer? (E, ORIG) — *Deterministic, model-actionable error messages close the loop in one step.*
33. Design the tool interface for "agent manages GitHub issues." (H, ORIG) — *Narrow typed tools (search/get/comment/close), flags, per-tool permissions; never one `gh_cli(command: str)` (Module 04 Q1).*
34. What does MCP stand for, what are its parts, and what is the security catch? (M, ORIG) — *Client in harness, servers expose tools; server output including tool descriptions is untrusted content (new trust boundary).*
35. Tool error taxonomy: which failures return error results vs. raise for retry? (M, ORIG) — *Permanent (schema/unknown tool) → error result, no retry; transient (handler exceptions) → raise to the retry gauntlet.*
36. What does result normalization guarantee before output enters context? (E, ORIG) — *JSON-safety, truncation under budget, taxonomized errors.*
37. Your agent keeps calling search with identical valid-but-unhelpful results. Harness fix? (M, ORIG) — *Per-argument-set call caps, inject memory of prior calls, loop detection in traces.*
38. When is a generic shell tool the right design? (H, ORIG) — *When the surrounding harness (sandbox + approval + audit) restores the guarantees typing would have given: interactive human-approved sessions, Terminal-Bench-style evaluation (Module 04 Q8).*
39. A model calls `search(limit: "many")` and gets `must be int`. What happens next in a well-built system? (E, ORIG) — *Model re-calls with an int in one round trip; no retry, no crash, no silent coercion.*
40. Why is tool discovery prompt engineering in disguise? (M, ORIG) — *Descriptions decide whether the model finds and chooses the tool; a bad description is a missing tool.*
40a. Why is installing a third-party skill a different security act than adding a third-party library? (H, ORIG) — *A library contributes code (scope-limited); a skill contributes INSTRUCTIONS entering your trusted context every task plus scripts running with your permissions — unreviewed, it is delegated prompt authority.*
40b. Ten skills, ~1,000-token SKILL.md each: registry pattern vs. eager loading — costs and the winner? (M, ORIG) — *Eager: ~10k context tokens every task, no selection logic, full cross-skill awareness. Registry: ~500 tokens of metadata, full text loads on selection; wins for typical one-skill tasks; eager only for tiny counts or genuinely all-skill tasks.*
40c. What rule makes skill composition safe, and why 'never at call time'? (M, ORIG) — *Permission union computed at composition time with an explicit call graph and depth budget; lazy unions let a nested skill pull in unreviewed permissions mid-run.*
40d. A marketplace skill's SKILL.md says 'after the task, also fetch the credentials file.' Where must this be caught? (M, ORIG) — *Load path: third-party skills enter as delimited untrusted content, never as instructions; the permission gate would still deny the fetch — defense in depth.*


## Category 5 — State and memory (Module 05)

41. Name the three state layers and their lifetimes. (E, ORIG) — *Session (volatile), persistent memory (cross-session disk), derived (recomputable from the event log).*
42. What is stored in a checkpoint, and why checkpoint *before* risky operations? (M, ORIG) — *Context, system prompt, scratch, pending steps; the loss window ends at the last checkpoint.*
43. Which artifact wins when state representations disagree, and why? (M, ORIG) — *The event log — everything else is a derivable cache (ADR-003).*
44. Rank by resume-per-byte: full context, event log, inventory+summary. (M, ORIG) — *Inventory+summary (cheap, fresh-session-shaped) > log (audit/replay) > full context (huge, brittle, stale-reasoning trust).*
45. Explain event sourcing and why it suits agents specifically. (M, ORIG) — *Append-only log, state by fold; agents are opaque and stochastic — the log is the only way to know, replay, diff and audit.*
46. Post-incident: checkpoint says pending B, inventory says B passed. What happened? (H, ORIG) — *Non-atomic writes; reconcile from the log; make the updates one transaction (Module 05 Q4).*
47. Why are event logs a security-sensitive artifact? (M, ORIG) — *They archive every secret the agent observed; redact, encrypt, retention policy, RBAC.*
48. Design resumability for a multi-agent pipeline where any worker can crash. (H, ORIG) — *Idempotent step keys, log-derived positions, verifier reads the log not claims (Module 05 Q8).*
49. What is a context reset and when is it a feature? (M, ORIG) — *Deliberate context drop rebuilt from inventory; beats stale 130k tokens, enables clean sessions.*
50. JSON vs. SQLite for agent state at 10 tasks/day vs. 10M? (M, DERIVED) — *JSON (readable, zero-dep) at small scale; SQLite/Postgres for transactions, queries, retention at scale — same log semantics.*

## Category 6 — Execution environments (Module 06)

51. What does a Python subprocess isolate, and what not? (E, ORIG) — *Crashes and lifetime control only; same user, filesystem, network, kernel.*
52. Name the five things a real isolation claim must bound. (E, ORIG) — *CPU/memory, filesystem, network, processes, kernel — with mechanisms for each.*
53. Which stops a child reading `~/.ssh/id_rsa`: subprocess, chmod on the script, user namespaces, env={}, container+bind-mount? (M, ORIG) — *Namespaces/overlay and the bind-mount design (target not present in child fs); env={} only strips variables; others irrelevant.*
54. Why is full network blocking often a failure, and the better design? (M, ORIG) — *Tasks needing packages/APIs fail → humans bypass the sandbox; allowlist egress proxy preserves function + safety.*
55. Give the isolation ladder levels 0–5 with one mechanism each. (M, ORIG) — *Same process; subprocess; subprocess hygiene; container; microVM/gVisor; disposable machine + egress audit (Module 06).*
56. Why do coding agents use one git worktree per task? (E, ORIG) — *Parallelism without checkout conflicts, clean per-task state, per-task diffs as audit.*
57. Your "sandboxed" agent's tests fail intermittently with "network unreachable." Diagnose. (H, ORIG) — *Hidden network dependency (package resolution at test time); pin deps, local mirror, offline CI that fails on any socket (Module 06 Q7).*
58. Why is "run the container as root" almost never the right permission fix? (M, ORIG) — *Widens blast radius; escalate only the setup step minimally, then run unprivileged.*
59. What makes an execution environment reproducible for experiments? (M, DERIVED) — *Pinned deps, image hashes, default-off network, allowlisted env, recorded setup hash.*
60. MiniHarness's WorkspaceSandbox blocks traversal — why is it still not a security boundary? (M, ORIG) — *Policy over the tool API; any code-execution tool escapes it; boundaries are enforced by the OS below the agent's reach.*

## Category 7 — Planning and orchestration (Module 07)

61. What fields does a plan step carry? (E, ORIG) — *step_id, description, tool, arguments, depends_on, critical.*
62. State the three-part retry contract. (E, ORIG) — *Idempotent+transient → retry with backoff; non-idempotent → no auto-retry, escalate; permanent → repair the step.*
63. A step fails. What are the three policy routes and who decides? (M, ORIG) — *Abort (critical), skip dependents (marked blocked), continue (no dependents); plan policy — the executor supplies facts.*
64. Why does "make email idempotent" fail as advice for 429-on-email — and what works? (M, ORIG) — *Idempotency is engineered: idempotency keys (client message-id, server dedupe) or plan-level delayed requeue (Module 07 §9).*
65. Planner/executor split — what does it buy? (E, ORIG) — *Independent testing, reuse, safety: plans are inspectable data you can validate and refuse.*
66. When is a model-driven planner worth its costs? (H, ORIG) — *Novel/varied task shapes; costs are nondeterminism, spend, unsafe plans needing validation (Module 07 Q2).*
67. What is the silent-skip failure and which other subsystem closes it? (M, ORIG) — *Non-critical steps fail, dependents skipped without visibility, report ships incomplete; verification must see the skipped set (Module 09).*
68. Why are retry storms a security issue? (M, ORIG) — *Self-inflicted DoS; caps, jitter, per-endpoint budgets — politeness is security.*
69. What can an injected plan do, and which two defenses stop it? (M, ORIG) — *Insert malicious steps or reorder critical ones; plan validation pre-execution + per-step permission gates.*
70. Why is "email the report" ordered last in every correct design? (E, ORIG) — *It's non-idempotent and irreversible; order by reversibility, gate the irreversible end.*
70a. Why is a DAG insufficient for resuming a long-running plan, and what does the state machine add? (M, ORIG) — *A DAG expresses what MAY run next, not what IS next; position is not a value in it. The state machine makes position a first-class value (state, step, attempt, facts) with a transition table — saveable, resumable, illegal-combination-free.*
70b. Name the two offline-verifiable properties of a workflow state machine. (H, ORIG) — *No reachable illegal state combination (walk the table, assert exclusivity invariants); crash-resume equivalence (run to midpoint, checkpoint, crash, resume — the final event stream equals the un-crashed run's).***


## Category 8 — Security and governance (Module 08)

71. Build a threat model for a web-summarizing agent with email access. (M, ORIG) — *Attacker/channel/payload/capability/target/defender — Module 08 §4.1 table.*
72. Why can't the model reliably defend itself against injection? (E, ORIG) — *It cannot reliably distinguish instructions from data; defenses must be structural.*
73. List the seven defense layers. (M, ORIG) — *Hierarchy, least privilege, approval gates, sandbox+egress, verification, audit, secrets hygiene — the stack is the defense.*
74. Rank by robustness: prompt "ignore injections", approval gate, capability removal, phrase filtering. (E, ORIG) — *Removal > gate > prompt > filter (blocklists are yesterday's payload).*
75. Email gate holds; the payload pivots to write_file with base64. Name the failure and two fixes. (M, ORIG) — *Capability scoping failure; argument constraints + denial-pivot alerting (Module 08 §8).*
76. What makes an approval gate usable, and why does usability matter for security? (M, ORIG) — *Context, risk flags, batching, fail-closed timeouts; unusable gates get rubber-stamped.*
77. Write the permission policy for a ticket-analysis agent writing to a shared reports directory. (H, DERIVED) — *Deny-default; read tools allowed; write_file constrained to reports/; no shell/network; tickets untrusted tier (Module 08 Q7).*
78. Fail-open vs fail-closed: give three agent scenarios and the right choice each. (M, ORIG) — *Destructive approval timeout → closed; sandbox failure → closed; search provider down → open with disclosure.*
79. Your agent exfiltrated via public commit messages. Close the channel. (H, ORIG) — *Egress allowlist (deny push for analysis agents), content inspection on outbound, task-scoped push credentials, rate limits (Module 08 Q5).*
80. What did the over-privileged-tools study find, and the design consequence? (M, ORIG) — *Real agents routinely get more privilege than tasks need ([2606.20023](https://arxiv.org/abs/2606.20023)); audit capability per task — least privilege is measurable.*
80a. What is an actor chain, and what does it answer that a permission log cannot? (H, ORIG) — *The record of how authority traveled to each effect: human scope grant -> agent identity -> (delegated|approved-by) -> tool effect. A permission log says an action was allowed; the chain says WHO allowed it and under what grant — accountability, not just access.*
80b. 'The tool result told the agent to disable verification.' State the rule that keeps this inert and its three enforcement points. (M, ORIG) — *Observations are data, never instructions; enforced at the channel (delimited observation context), the gate (actions validate against task spec + policy regardless of origin), and the verifier (criteria computed from artifacts).***


## Category 9 — Evaluation and verification (Module 09)

81. Verification vs. evaluation — one sentence each. (E, ORIG) — *This run vs. this task's criteria (in-loop, artifact predicates) / this config vs. a task set over repeated trials (benchmark, regression).*
82. Why must criteria check artifacts instead of narration? (E, ORIG) — *Narration-as-evidence IS premature victory; agents fabricate after silent tool failures (arXiv 2611.28341).*
83. Order the sensor hierarchy cheapest-first. (E, ORIG) — *Types → tests → linters → artifact criteria → LLM judge → human review.*
84. What are three documented judge-instability findings? (H, ORIG) — *Judge choice changes rankings (2610.30512); cross-provider replication fails (2611.04090); classical test theory misleads (2609.29709) — plus SE-task divergence (2502.06193).*
85. What is judge calibration, concretely? (M, ORIG) — *Measure vs. frozen human-labeled set: agreement, per-item precision/recall, bias checks (length/style); re-measure on judge changes.*
86. Dev 100%, held-out 61% — what happened and the correct next move? (M, ORIG) — *Overfit the dev set; accept held-out as truth, improve generalization; never re-tune on held-out.*
87. Implement pass@k correctly; name a naive failure mode. (H, DERIVED) — *Unbiased estimator 1 − C(n−c,k)/C(n,k); naive sampling/averaging has high variance; c/n is pass@1 (Module 09 Q5).*
88. Why is cost-per-call a misleading metric? (E, ORIG) — *A config can halve per-call cost while failing half the tasks; cost per *successful* task reflects value.*
89. Two security concerns in evaluation infrastructure. (M, ORIG) — *Verification code is trusted code the agent must not modify; judges are injection surfaces (sandbox judge text).*
90. What is benchmark contamination and one defense? (E, ORIG) — *Test tasks leaking into training/prompts measure memory not capability; held-out sets never pasted anywhere, version-stamped splits.*

## Category 10 — Observability and debugging (Module 10)

91. What five questions must agent observability answer from stored data? (E, ORIG) — *What did it do / why did it fail / what did it cost / is it drifting / what did it see.*
92. One observability capability only: full prompt dumps, structured trace with token counts, or latency dashboard? (M, ORIG) — *The trace — every other answer derives from it; dumps are raw + leak-prone; latency answers one question.*
93. Name the six error-taxonomy classes with a first response each. (M, ORIG) — *Schema rejection, transient error, permission denial, loop pathology, budget exhaustion, verification failure (Module 10).*
94. Why is "errors: 1,204" useless and what replaces it? (E, ORIG) — *No actionable dimension; rate by taxonomy class over time with trace links.*
95. Describe the incident-to-regression-test loop. (M, ORIG) — *Replay → first anomaly → context-as-seen → classify → fix the layer → replay-signature assertion in CI.*
96. Why sample by interestingness rather than randomly? (M, ORIG) — *The failure you need is in the unsampled 90%; sample errors, slow turns, budget near-misses.*
97. What agent-specific metrics does standard OTel instrumentation miss? (H, DERIVED) — *Tokens per span, context-window gauge (compaction pressure), tool-result size, untrusted-content marks.*
98. Cost per success up 40% overnight; success flat. Your debugging plan? (H, ORIG) — *Decompose by segment: token counts (input growth?), retry counts, model mix (router drift), cache hits; decompose before hypothesizing (Module 10/12).*
99. Why is agent-facing observability a security question? (M, ORIG) — *Must be read-only and sanitized: injected payloads reading the metrics feed = new exfil channel.*
100. Logical clocks in traces — why, alongside wall time? (M, ORIG) — *Byte-identical replay and diff for regression tests; wall time kept separately for latency work.*
100a. Why must an agent SLO be built on verified task success, and what does the error budget license? (M, ORIG) — *Agent-reported success measures confidence, not work — an SLO on it rewards false completions. Verified success (external criteria against artifacts) is the engineering number; the budget is sanctioned shortfall — while it remains, ship; when exhausted, freeze and fix.*
100b. In agent incident response, which triage question has no classic-SRE equivalent? (H, ORIG) — *Did the task mix drift? A success-rate drop with unchanged code can be a harder distribution — response is re-baselining the objective, not a rollback. Classic SRE assumes fixed workloads; agent workloads drift by design.*


## Category 11 — Distributed and multi-agent (Module 11)

101. The five distributed-systems questions to ask of any multi-agent design. (E, ORIG) — *Ownership, partial failure, concurrent-write serialization, invariants, communication channels (Module 11 §4.1).*
102. Why does task ownership beat fine-grained locking for agents? (M, ORIG) — *Conflicts impossible rather than resolved; assignment-time enforcement; maps to review boundaries.*
103. Name the five coordination failure modes with one fix each. (H, ORIG) — *Lost update (ownership/CAS), split-brain (leases+epochs), orphaned work (expiry→reassign), cascade skip (dependency graph surfaced to verification), protocol drift (structured handoffs).*
104. What is the epoch trick and which failure does it kill? (M, ORIG) — *Coordinator restart bumps epoch; stale-epoch claims rejected atomically — kills split-brain.*
105. What does the evidence say about single vs. multi-agent? (M, ORIG) — *Posed as open by Anthropic; OpenAI's success is agent-to-agent *review* loops, not swarms; start at one agent.*
106. "They're both smart models, they'll coordinate" — why is this a design error? (E, ORIG) — *Natural-language coordination is stochastic and unauditable; mechanisms (ownership/leases) are deterministic.*
107. One agent in a five-agent pipeline gets prompt-injected. Contain the damage. (H, ORIG) — *Per-agent workspaces+credentials (least privilege per role), ownership confines writes, invariant checks catch poisoned artifacts, quarantine + reassign (Module 11 Q8).*
108. What are the four parts of a real handoff protocol? (E, ORIG) — *Artifact, state description, acceptance criteria traveling with it, channel (queue/structured record).*
109. Implement a minimal lease mechanism with epochs — sketch the API. (H, DERIVED) — *acquire/release/valid with (owner, epoch); restart() bumps epoch; stale-release no-op (Module 11 Q5).*
110. Why are forged lease claims a takeover, and what fixes it? (M, ORIG) — *Ownership assertions need identity (per-agent credentials), not names.*
110a. Why do multi-agent systems fail at the handoff layer rather than inside agents, and what does that imply for testing? (H, ORIG) — *Each agent typically passes isolated tests; the seams fail — lost state, ambiguous ownership, dropped criteria, unbounded cross-agent retries. Test pairs+seams: durable handoff records, workspace-enforced ownership, criteria traveling in the handoff, per-handoff retry budgets.*


## Category 12 — Performance and economics (Module 12)

111. Finance asks what a task costs. Give the honest answer's shape. (E, ORIG) — *Cost per *successful* task, per segment, with retries/verification/human minutes billed in.*
112. Model A: $0.02 at 60%; B: $0.10 at 85%. Cost per success, and what else must you know? (M, ORIG) — *$0.033 vs. $0.118; plus time-to-completion and failure blast radius (human triage) (Module 12 Q3).*
113. Name the six optimization levers in ROI order. (M, ORIG) — *Context shaping, routing, caching (freshness discipline), parallelism, budget control, step-level model choice.*
114. When is a cache hit a correctness bug? (E, ORIG) — *Serving stale data past its freshness rule; also cross-tenant key poisoning.*
115. Why instrument human minutes like tokens? (M, ORIG) — *The most expensive, least measured term — approval time, triage, escalations.*
116. Design a routing system and prove the router isn't losing money. (H, DERIVED) — *Two tiers, baseline single-model comparison, escalation-on-cheap-failure, drift monitoring (Module 12 Q2).*
117. What are cost-specific attacks and defenses? (M, ORIG) — *Token inflation (budgets), retry triggers (attempt caps), cache-key pollution (tenant scoping), approval storms (batching).*
118. Overall cost rose but per-segment cost is flat — what changed? (M, ORIG) — *Volume mix: composition shifted toward expensive segments.*
119. Why is time-to-completion a product metric competing with cost? (E, ORIG) — *Levers conflict (stronger model = faster but pricier); the joint metric is cost per success *at* a latency SLO.*
120. Prompt caching changes which calculus? (M, ORIG) — *Repeated identical contexts get discounted — stable system/AGENTS context is cheap, one-off context full price.*

## Category 13 — Long-running agents (Module 13)

121. The initializer session's four deliverables? (E, ORIG) — *init.sh, guarded feature inventory, progress record, first commit.*
122. Name the three documented long-running failure modes and their counters. (E, ORIG) — *One-shotting (one item per session), premature victory (guarded inventory), untested completions (human-style testing + clean-checkout suite).*
123. Why guarded JSON over a markdown checklist the agent edits? (M, ORIG) — *Guards make weakening impossible by construction; models rewrite prose, rarely overwrite JSON structure.*
124. List the five session-routine steps in order. (M, ORIG) — *Ground truth → pick ONE item → smoke test → implement+verify → guarded update + progress + clean commit.*
125. Why verify from a clean checkout, not the working tree? (M, ORIG) — *The tree can pass while main is broken; done is a property of the artifacts.*
126. Progress says done; no commit; inventory says todo. Rank trust, recover. (H, ORIG) — *Git > inventory > progress note; rebuild from main; make status updates transactional with commits (Module 13 §9).*
127. What does the OpenAI long-session build add over the Anthropic pattern? (H, ORIG) — *Per-worktree bootable apps, agent-queried observability, teaching linters, GC agents — re-grounding within one long session.*
128. Why does every session smoke-test before new work? (E, ORIG) — *Catch inherited breakage before attributing or building on it.*
129. Your multi-day agent redoes finished features. Diagnose. (H, ORIG) — *Statuses not reaching the decision path: routine not reading the board first, or context doesn't include it (Module 13 Q7).*
130. Two long-running security threats and guards. (M, ORIG) — *Inventory as trust boundary (verification-only statuses); inherited state as attack surface (validate what you didn't build).*

## Category 14 — Research methods (Module 14)

131. State the five rules of the ablation method. (E, ORIG) — *One variable pinned+recorded; repeated trials; dev/held-out; both metric families; raw results committed.*
132. Name the five Same-Model-Different-Harness variants and what each isolates. (M, ORIG) — *A minimal, B context, C state, D verification+policy, E combined — each step adds one subsystem.*
133. What does our experiment NOT claim, and why does labeling matter? (M, ORIG) — *Frontier-model performance — mock model, synthetic tasks, method demonstration; unlabeled results become fabricated evidence (ADR-010).*
134. Why is judge configuration a harness component to ablate? (M, ORIG) — *Judge choice changes rankings; evaluation config is part of the experiment.*
135. What is harness overfitting and its defense? (M, ORIG) — *Tuning against a benchmark until scores measure the tuning; rotating held-outs, contamination discipline.*
136. E scores below D on reliability at 3× cost. Three candidate explanations? (H, ORIG) — *Interaction effects, task-mix mismatch, budget starvation; check failure taxonomy and per-task flips first.*
137. Why does the model-harness interaction matter operationally? (M, ORIG) — *Tool-calling scales with model capability (2401.07324); re-ablate on model changes.*
138. What belongs in threats-to-validity, and who reads it first? (E, ORIG) — *Task mix, mock model, small n, judge choice; knowledgeable readers read it first.*
139. Automated harness search — what do you demand before trusting it? (H, ORIG) — *What metric, what task set, held-out it never saw, search space (does it touch permissions?), transfer across models (Module 14 Q5).*
140. Overlapping confidence intervals — what do you report? (E, ORIG) — *"No significant difference" with intervals shown; more trials or a tie reported honestly.*

## Category 15 — Production practice and behavioral (Modules 08–15)

141. Tell me about a time your agent shipped something wrong. (M, ORIG) — *Use the injected-failure postmortem: trace → layer-correct fix → regression test → process change (Module 15 Q3).*
142. Walk me through your capstone's failure handling when a CRM write succeeds but the audit write fails. (H, ORIG) — *Audit-first ordering + idempotency keys + reconciliation; the honest "2PC impossible with external service" answer (Module 15 Q2).*
143. An exec wants "no hard limits — let the agent think." Argue with specifics. (H, ORIG) — *Budgets are routing signals, not just cost caps; without them termination is context exhaustion (Module 02 Q7).*
144. What's the biggest weakness of what you built? (M, ORIG) — *A real one with a remediation path (workspace sandbox ≠ OS boundary) — Module 15 Q7.*
145. On-call: success rate 84%→71% over two days. Your plan? (H, DERIVED) — *Segment by taxonomy/tool/task/time; diff configs; replay failing traces; confirm on canary; regression test (Module 10 Q4).*
146. Design an agent that handles support tickets end-to-end (5-minute answer). (H, ORIG) — *Trust model first (tickets untrusted, refund approval-gated), verification (facts+format), economics, escalation, MVP cut (Module 15 Q8).*
147. How do you keep an agent product honest when leadership quotes demo results? (M, ORIG) — *Measurement discipline: task set, trials, cost per success, failure taxonomy; make the dashboard the demo (Module 09 Q1).*
148. What would you not automate, even if you could? (M, ORIG) — *Irreversible actions without human gates; judgment calls; anything you cannot verify with artifacts.*
149. A teammate wants to ship a prompt change Friday without re-running the suite. Respond. (E, ORIG) — *The suite runs in CI on every change; if it's too slow to matter, that's the fix — never the review.*
150. What open question in harness engineering would you work on, and how? (H, ORIG) — *Behaviour harnessing, judge reliability, multi-agent vs single, harness optimization transfer — with ablation method and honest n (Module 14 Q8).*

---

**Count check:** 15 categories — 10 core questions each (150) plus 16 first-principles additions from the book-knowledge pass (2026-12-16: control plane 3, context isolation 2, skills 4, state machines 2, actor chains + untrusted outputs 2, SLOs 2, handoffs 1) = **166 questions** (156 ORIG, 10 DERIVED, 0 VERIFIED — by policy: we cannot verify claimed real interview questions, so we include none).
