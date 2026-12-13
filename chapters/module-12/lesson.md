# Lesson — Performance and economics

## 1. A practical problem

A team's agent product ships. Finance asks what a task costs. The team answers with an average: "$0.11 per task." Six weeks later a customer with harder tasks pays $1.40 per task and churns. The average was true and useless.

Two things were hidden in it. First, the *denominator*: $0.11 was per *attempted* task — failures were billed to nowhere, while retries doubled spend on hard tasks. Second, the *distribution*: easy tasks cost $0.02, hard ones $1.40+, and the mix defined the average. Economics is not a dashboard number; it is a per-segment, per-outcome measurement system — the same discipline as Module 09, applied to money.

## 2. Learning objectives and prerequisites

See the [module README](README.md). This module builds on accounting (Module 10's ledger) and evaluation (Module 09 — cost only means something relative to success).

## 3. Predict before you read

> **Prediction:** Model A: $0.02/task, 60% success. Model B: $0.10/task, 85% success. Which is cheaper *per successful task*, and what additional number would you want before routing customers between them? Compute the first part (answer in §4.1); then check what you missed.

## 4. First-principles explanation

### 4.1 The only metric that matters: cost per successful task

The §3 math: A = $0.02/0.60 = **$0.033 per success**; B = $0.10/0.85 = **$0.118 per success**. A wins by 3.6× — *as a pure math result*. What you missed: **time-to-completion and blast radius of failure**. If A's 40% failures each cost a human 10 minutes of triage, the "cheap" model is not cheap: human minutes are the dominant cost term. Per-success cost is the right *unit*, but the ledger must price everything: retries, verification, human escalation. MiniHarness's `accounting.py` implements exactly this shape — `cost_per_success(ledgers, successes)` — and our benchmark suite reports it per configuration (see [experiments/](../../experiments/)).

### 4.2 The optimization levers, ordered by ROI

1. **Context shaping** (biggest, always available): smaller assembled context = fewer prompt tokens = lower cost *and* often *better* quality (less noise). Retrieval over pasting (Module 03), tool-result truncation, compaction.
2. **Routing**: cheap model for easy steps, strong model for hard ones. Route on task features (length, domain, first-attempt failure signals). Even a two-tier router captures most of the savings — and *measured* against a single-model baseline (Module 09 discipline).
3. **Caching**: exact-match (tool results, embeddings, prompts) and semantic (same question, previous answer). Must respect freshness rules (a cache hit on stale data is a correctness bug wearing a cost hat) — our collectors' 24 h TTLs are the pattern in miniature.
4. **Parallelism** (Module 11): independent steps concurrently — wall-clock down, token cost unchanged, added coordination risk. Time-to-completion is a product metric, not just comfort.
5. **Budget control**: per-task token budgets that *route to human* rather than retry forever. Budget exhaustion as routing (Module 02), not as waste.
6. **Model choice per *step*, not per task**: strong model for planning, small model for formatting — the agent-loop shape makes step-level routing natural.

### 4.3 Pricing realities (and their traps)

- Prices change; **record them with dates and sources** (our `DEFAULT_PRICES` are labeled illustrative teaching values — update from your provider before drawing conclusions).
- Token counts differ by tokenizer; per-provider accounting is the source of truth, character estimates are planning aids (MiniHarness's ~4 chars/token is a labeled approximation).
- **Prompt caching / batch tiers** can cut costs materially — but cached-token economics change the context-shaping calculus (repeated big contexts get cheaper; one-off contexts don't).
- Latency costs are real but asymmetric: a coding agent can work 60 s; a chat user cannot wait 60 s for every turn.

### 4.4 Quality-cost trade-offs, quantified

The general shape: spending more (bigger model, more retries, more verification) buys success rate *sub-linearly*. The decision point is where the marginal dollar buys less than the marginal failure costs (human triage, churn, SLA). That's an empirical curve per product, drawn from the experiment framework of Module 09 — and the honest answer is that you cannot draw it without per-segment success/cost data.

### 4.5 Resource accounting beyond tokens

An agent's footprint: tokens (money), wall-clock (user time), compute (sandbox minutes), API calls (rate limits), human minutes (review/approval/escalation). The last is routinely the most expensive and the least measured. Instrument it like the rest (approval-time logging in the event log is one line).

## 5. Architecture diagram

```mermaid
flowchart LR
    T[task] --> RT{router<br/>task features}
    RT -->|easy| SM[small/cheap model]
    RT -->|hard| FM[strong model]
    SM & FM --> LOOP[agent loop<br/>context-shaped]
    LOOP --> CACHE[cache layer<br/>exact + semantic]
    CACHE -.hits.-> LOOP
    LOOP --> LEDGER[ledger:<br/>tokens, time, cost, human minutes]
    LEDGER --> METRIC[cost per SUCCESSFUL task<br/>per segment]
    METRIC -.feedback.-> RT
```

## 6. Minimal runnable example

`examples/run_example.py` computes the economics of three configurations on the same task set, using MiniHarness's accounting: a single expensive model, a single cheap model, and a two-tier router — with per-segment success and cost, and the derived cost-per-success ranking. (Prices are the labeled illustrative values; the *method* is the deliverable.)

```bash
python chapters/module-12/examples/run_example.py
```

## 7. Realistic industry application

- Production benchmarking of evolving agents is its own discipline ([2609.21267](https://arxiv.org/abs/2609.21267)): cost and quality tracked together as agents change.
- Every serious deployment runs routing tiers and prompt caching — the economics are why small models still ship.
- Forward-deployed engineers price customer deployments exactly this way: per-segment cost per success, or the deal loses money ([FDE-Field-Guide](https://github.com/AdilShamim8/FDE-Field-Guide) covers the customer-facing side).

## 8. Failure scenario (watch it happen)

**The retry spiral, priced:** a task fails, the harness retries with the same config, and again — 4 attempts × $0.35 = $1.40 for a task that always fails, *plus* the human who eventually looks at it. The ledger makes it visible: cost per success → ∞ for that segment. The fixes: attempt caps with *config escalation* (switch strategy, not just retry — Module 07's failure routing), and segment-level circuit breakers (stop burning money on a task shape until it's fixed). The example computes a miniature spiral.

## 9. Debugging and recovery exercise

Dashboard: overall cost per success up 22% this month; success rate flat. Segment table: "short tasks" flat, "document analysis" +80% cost. What do you look at next, and what are the likely causes?

<details><summary>Check your diagnosis</summary>

Drill into document-analysis traces: token counts per task (did inputs grow — larger docs? less truncation?), retry counts (a tool degraded), model mix (did the router drift toward the strong model?), cache hit rate (did a prompt change break cache keys?). Most likely: an upstream format change grew contexts (check assembled-token gauges) or a prompt "improvement" defeated caching. The method: cost change = Σ (per-segment volume × per-segment cost); decompose before hypothesizing.
</details>

## 10. Trade-offs and alternatives

| Decision | Upside | Cost |
| --- | --- | --- |
| Cheap-first routing | Large cost cuts on easy tasks | Routing errors (hard task on cheap model = failure + retry spiral) |
| Strong-model-only | Simpler; fewer failure modes | 5–10× cost on easy work |
| Aggressive caching | Cheap repeats | Staleness bugs; cache-key maintenance |
| More retries | Higher eventual success | Non-linear cost; hides config problems |
| Step-level model choice | Best fit per step | More moving parts; per-step accounting |
| Human escalation budget-capped | Caps the spiral | Escalation capacity is the new bottleneck |

## 11. Security considerations

1. **Cost attacks exist**: adversarial inputs designed to inflate token consumption (huge documents, loops that trigger retries) — per-task budgets are the defense (DoS protection, Module 02/06).
2. **Cache poisoning**: injected content cached and served to later tasks — cache keys must not mix untrusted content across tenants; TTL + scoping discipline.
3. **Routing leakage**: what the router reads (task features) is often user data — treat routing logs with the same care as prompts (retention, redaction).

## 12. Common mistakes

1. Reporting average cost per *attempt* and calling it per-task economics.
2. Not billing retries, verification calls, and human minutes into the task's cost.
3. Optimizing token count while success rate drops — always net against success (Module 09).
4. Routing by intuition; never measuring the router against a single-model baseline.
5. One-time price snapshots treated as physics (prices move; record dates).
6. Ignoring wall-clock as a cost because "compute is cheap" — user time isn't.

## 13. Interview questions

[interview-prep.md](interview-prep.md).

## 14. Active recall and practice quiz

[quiz.md](quiz.md).

## 15. References

Code: [`harness/accounting.py`](../../harness/accounting.py), Lab 12. Research: production benchmarking — [2609.21267](https://arxiv.org/abs/2609.21267). Cross-links: FDE-Field-Guide (deployment economics), [experiments/](../../experiments/) (our measured cost-per-success reporting).

## 16. Completion criteria

- [ ] Computed cost-per-success for two configs by hand (§3) and in code (example)
- [ ] Ranked the six optimization levers and defended the ordering
- [ ] Identified the hidden human-minutes term in a cost model you sketched
- [ ] Scored ≥ 8/10 on the quiz
