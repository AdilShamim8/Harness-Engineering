# Lab 12 — Model routing and cost accounting

**Module:** [12 — Economics](../../chapters/module-12/README.md) · **Level:** 4 · **Effort:** ~2.5 h

## Problem statement

Build a two-tier router (cheap for easy, strong for hard), account tokens per task, and derive the metric that decides everything: **cost per successful task** — including the human-triage term for failures. Compare against single-model baselines.

**Setup:** `pytest labs/lab-12-model-routing-cost/test_solution.py` · work in `solution/routing.py` using `harness.accounting`.

## Learner tasks

1. `route(task)` — feature-based routing (task length/domain cues) with a promote-on-failure path.
2. `run_config(model_for, tasks, prices, human_triage_usd)` — per-task ledgers, successes, failures, spend, cost-per-success **with** the human term.
3. Show the trap: cheap-only looks cheapest per attempt until failures are priced.

## Break step (mandatory)

`break_payload.py` runs the §1 lesson scenario: router wins on TCO once human triage is priced in; without it, cheap-only looks best. Record both numbers — the difference is the hidden cost of failure.

## Assessment rubric

| Criterion | Pass requires |
| --- | --- |
| Routing table | easy→cheap, hard→strong, failure promotes |
| Cost accounting | per-task ledgers; human term billed |
| Honesty | prices labeled illustrative; both metrics reported |
