# Module 12 — interview prep

Provenance: **ORIGINAL PRACTICE QUESTION** unless noted.

---

**Q1.** *(performance/cost · mid · medium)* "Finance asks: what does one agent task cost us? Walk them through the honest answer."

**Expected answer:** Not one number: cost per *successful* task, per segment. Denominator discipline (bill retries, verification calls, human escalation to the task), distribution across segments, and success rates per segment. Then the decision-relevant view: which segments lose money, what the levers are (routing, caching, context shaping) and their measured effect.

**Rubric:** 3 = per-segment per-success framing + full billing of hidden terms; 2 = average cost with caveats; 1 = "$0.11 per task."
**Follow-up:** "Overall cost rose but per-segment cost is flat. What changed?" (Volume mix — the composition shifted toward expensive segments.)

---

**Q2.** *(performance/cost · senior · hard)* "Design a routing system for a support agent. How do you know the router isn't losing you money?"

**Expected answer:** Route on task features (length, domain, first-attempt signals); start two-tier; *baseline*: single strong model on the same task set. Measure per-segment success and cost per success for (a) strong-only, (b) routed. Router wins only if cost-per-success drops without success dropping; guard against routing errors with escalation (cheap-model failure signals → promote to strong instead of retrying cheap). Continuously monitor drift: router metrics against the baseline, per-segment.

**Rubric:** 3 = baseline discipline + escalation-on-failure + drift monitoring; 2 = "route by task length"; 1 = routing without measurement.
**Misconception to catch:** comparing routed cost to *last quarter's* cost instead of a concurrent baseline.

---

**Q3.** *(performance/cost · junior · easy)* "Cheap model at $0.02, 60% success. Strong at $0.10, 85%. Which do you deploy?"

<details>
<summary>Expected answer</summary>
Compute per-success ($0.033 vs $0.118) — then refuse to decide on that alone: time-to-completion and failure blast radius (human triage) can flip it. If failures are cheap to absorb (auto-retry with different config, no human), cheap-first with escalation may win; if every failure costs a human, strong-first may be cheaper overall.
</details>

**Rubric:** 3 = math + the two missing terms; 2 = math only; 1 = picks by brand.

---

**Q4.** *(performance/cost · mid · medium)* "Where's the biggest cost lever in an agent: model choice, caching, or context shaping?"

<details>
<summary>Expected answer</summary>
Context shaping, typically: smaller assembled contexts cut prompt tokens on every call (dominant cost component) *and* often improve quality (less noise) — a rare free lunch. Model choice/routing is second; caching third (and carries staleness risk). The honest caveat: measure — the ranking depends on your traffic shape; one-off-heavy traffic gets little from caching, repeated-context traffic gets a lot.
</details>

**Rubric:** 3 = shaping with the quality co-benefit + traffic-shape caveat; 2 = "routing"; 1 = "use a cheaper model."

---

**Q5.** *(performance/cost · senior · medium)* "You find a task shape that always fails after 4 retries. It's 3% of traffic. What's the economics fix?"

**Expected answer:** Circuit-break the shape: per-segment attempt caps with config escalation (switch strategy after failure, not more of the same), then route to human with full context. The spiral math: 4 × cost × 3% of traffic plus human minutes — capping at 1 attempt + early human handoff is usually cheaper than the retries that never work. Root-cause in parallel (why does this shape always fail?).

**Rubric:** 3 = attempt-cap + escalation + root-cause track; 2 = "stop retrying"; 1 = "retry more carefully."

---

**Q6.** *(performance/cost · mid · medium)* [DERIVED FROM PUBLIC JOB REQUIREMENTS] "Your agent's latency is dominated by the strong model's 20s median response. Users complain. What are your options, ranked?"

**Expected answer:** 1) Step-level routing: strong model for planning only, fast model for execution steps. 2) Streaming output — perceived latency drops even when total time doesn't. 3) Parallelize independent tool calls/steps. 4) Caching repeated contexts (prompt cache) and tool results. 5) Speculative execution: start the cheap model while the strong one decides, discard on disagreement (advanced). Honest note: some latencies are irreducible without quality loss — measure which steps users actually wait on (interaction design: async with notifications).

**Rubric:** 3 = routing + streaming + parallelism + the irreducible-latency honesty; 2 = "use a faster model"; 1 = "add loading spinners."

---

**Q7.** *(performance/cost · senior · hard)* "Adversarial inputs inflate your costs. Threat-model the economics."

**Expected answer:** Attacks: token inflation (huge documents — context cost), retry triggers (malformed-but-valid calls that fail), cache-key pollution (force misses), approval-storms (trigger 'ask' gates to burn human time). Defenses: per-task and per-tenant budgets (DoS cap), input-size limits, attempt caps with escalation, rate limits, cache-key tenant scoping, approval batching, anomaly alerts on cost per task/tenant. Framing: cost is an attack surface; budgets are the security boundary.

**Rubric:** 3 = attack list mapped to defenses + budgets-as-boundary framing; 2 = "add rate limits"; 1 = "monitor costs."

---

**Q8.** *(performance/cost · mid · easy)* "What does 'time-to-completion' mean for an agent, and why does it compete with cost?"

<details>
<summary>Expected answer</summary>
Wall-clock from task start to verified completion. Competes with cost because the levers conflict: stronger models are faster per step but pricier; parallelism costs coordination; more retries add time and money. The right metric set is joint: cost per successful task *at* a latency SLO — optimize one and you drift on the other.
</details>

**Rubric:** 3 = joint metric framing; 2 = "how long the task takes"; 1 = latency trivia.
