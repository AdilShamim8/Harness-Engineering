# Lab 19 — SLOs and error budgets from real experiment data

**Module:** [10 — Observability and debugging](../../chapters/module-10/README.md) · **Level:** 4 · **Effort:** ~2.5 h

## Learning objective

Define a service-level objective on *verified* task success, compute the
error budget from actual run records, then read the budget the way a
reliability engineer does: as permission to be imperfect on a schedule.
Every number in this lab comes from this repository's own executed
experiment data (`experiments/results/raw.jsonl`) — nothing is invented.

**Prerequisites:** Module 09 (external evaluation), Module 10 (§4.6 SLOs),
Lab 16 (regression eval).

## Problem statement

"Is the harness good?" cannot be answered; "did verified success meet the
objective over this window, and how much error budget is left" can. You
will compute it from raw run records: per-run `success` (the *external*
evaluator's verdict, never the agent's claim), `agent_reported` (the claim
kept separate), latency (`duration_ms`), tokens, and cost.

## Architecture diagram

```mermaid
flowchart LR
    R[raw.jsonl run records] --> V[verified success rate]
    R --> F[false-completion rate<br/>agent_reported != success]
    R --> P95[p95 latency]
    R --> C[cost per success]
    V -->|"target: >= 2/3"| SLO{SLO met?}
    SLO -->|yes| B[budget remaining<br/>license to ship]
    SLO -->|no| A[burn alert<br/>freeze and fix]
```

## Starter code

Work in `solution/slo.py`. The starter loads
`experiments/results/raw.jsonl` (45 runs: 5 configs × 3 tasks × 3 trials)
and gives you a record type. The data is real executed output from the
deterministic experiment suite — read-only for this lab.

## Learner tasks

1. `verified_success_rate(records)` — fraction of runs with `success=True`.
   Must be computed from the external evaluator's field, never from
   `agent_reported`.
2. `false_completion_rate(records)` — fraction where the agent *claimed*
   completion but verification failed (`agent_reported and not success`).
   This is the honesty signal: high means the agent's self-report lies.
3. `p95_latency_ms(records)` — p95 of `duration_ms`.
4. `cost_per_success(records)` — total cost over *verified* successes;
   `None` when nothing succeeds (undefined, not zero).
5. `error_budget(target, records)` — allowed failures for the window
   (`(1 - target) * len(records)`) and how much of it the run data spent.
   Then the burn verdict: *met*, *within budget*, or *exhausted*.
6. Break step: compute the budget at target 1.0 (100%) — the budget is
   *zero* — and watch one failure exhaust it. Absolute SLOs buy absolute
   alerts: noisy, and that is the lesson.

## Expected behavior

For the committed data: verified success 2/3 (the lazy-write task fails
all 15 of its runs by design — that is the honest baseline the budget must
absorb), false-completion rate 1/3 (15 claimed-but-failed runs, all on
lazy-write), p95 latency in single-digit milliseconds (mock model),
cost-per-success $0.0 (mock pricing; the *undefined* case is exercised in
tests with a synthetic empty-success subset, clearly labeled).

## Break step (mandatory)

Set the target to 100%: the error budget is zero, so the single lazy-write
failure exhausts it instantly and every window is red. That is not a
deeper insight — it is an unusable objective. Then set it to 2/3 (the
honest number for this task mix) and watch the budget cover exactly the
known failure class. The lesson: an SLO below achievable reality is pager
noise; one at reality is a contract you can keep.

## Independent verification

`pytest labs/lab-19-slo-error-budget/test_solution.py` — six checks: the
verified rate computed from the external field only, the false-completion
rate, p95 latency, cost-per-success undefined when nothing succeeds, the
2/3-target budget verdict (met with exact budget math), and the 100%-target
break verdict (exhausted by one failure).

## Reference solution

`solution/slo.py` — pure functions over the real run records; no network,
no APIs, deterministic.

## Production limitations

- The data is a 45-run window from a deterministic mock-model suite; real
  SLOs need larger windows and live measurement. The *method* (which
  field, which arithmetic, which verdicts) is what transfers.
- Budget-burn *alerting over time* (rate-of-burn, multi-window) needs a
  time series; the lab computes a single-window budget, which is the
  foundation of it.
- Cost per success uses the mock's $0 pricing; the formula's undefined
  case (nothing succeeds) is the part worth internalizing.
