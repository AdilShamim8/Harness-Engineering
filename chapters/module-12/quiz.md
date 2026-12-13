# Module 12 quiz — active recall

**Q1.** Model A: $0.02/task at 60%; model B: $0.10/task at 85%. Cost per success for each, and what else must you know?

<details><summary>Answer</summary>

A = $0.033, B = $0.118. Also: time-to-completion and the cost of failures (human triage minutes) — cheap-per-success can lose when failure blast radius is priced in.
</details>

**Q2.** Why is "average cost per task" a dangerous dashboard number?

<details><summary>Answer</summary>

It hides the denominator (attempts vs. successes — failures billed to nowhere) and the distribution (segment mix defines the average; a customer with hard tasks pays a different reality).
</details>

**Q3.** Name the six optimization levers in ROI order.

<details><summary>Answer</summary>

Context shaping (fewer tokens, often better quality), routing (cheap for easy), caching (with freshness discipline), parallelism (wall-clock, not tokens), budget control (exhaustion routes to human), step-level model choice.
</details>

**Q4.** When is a cache hit a correctness bug?

<details><summary>Answer</summary>

When it serves stale data past its freshness rule — caching must respect TTL/scoping; a hit on stale data is a bug wearing a cost hat. (Also: poisoning across tenants via cache keys mixing untrusted content.)
</details>

**Q5.** What does "budget exhaustion as routing, not waste" mean?

<details><summary>Answer</summary>

A task hitting its token/turn budget should exit to a decision point (human, different config, decomposition) — not retry forever; spirals are the failure of leaving this undone.
</details>

**Q6.** Why instrument human minutes like tokens?

<details><summary>Answer</summary>

They are routinely the most expensive and least measured cost term — approval time, triage of failures, escalations. One event-log line captures approval time; without it, per-success cost is fiction.
</details>

**Q7.** How do prompt-caching tiers change the context-shaping calculus?

<details><summary>Answer</summary>

Repeated identical big contexts get much cheaper (cache hits) — so stable, repeated system/AGENTS context is effectively discounted, while one-off context stays full price. Shaping strategies shift accordingly.
</details>

**Q8.** Give the decomposition method when cost per success jumps.

<details><summary>Answer</summary>

Cost = Σ (segment volume × segment cost): decompose by segment, then within the moved segment check token counts (input growth?), retry counts (tool degradation?), model mix (router drift?), cache hit rate (key changes?) — before hypothesizing.
</details>

**Q9.** Name two cost-specific attacks and their defenses.

<details><summary>Answer</summary>

Token-inflation attacks (huge inputs, retry-triggering loops) → per-task budgets; cache poisoning (injected content served to later tasks) → tenant-scoped keys, TTLs, untrusted-content separation.
</details>

**Q10.** Why are one-time price snapshots a methodological error?

<details><summary>Answer</summary>

Prices change and differ per provider/tier; conclusions inherit the snapshot. Record prices with dates and sources (ours are labeled illustrative), and re-derive economics when prices move.
</details>
