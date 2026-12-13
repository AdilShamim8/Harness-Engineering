# Lab 15 — Event replay and debugging

**Module:** [10 — Observability](../../chapters/module-10/README.md) · **Level:** 3 · **Effort:** ~2.5 h

## Problem statement

The event log is ground truth. You will build replay (timeline rendering), semantic diffing (are two runs identical?), and a **regression assertion**: a past failure's signature must never silently return.

**Setup:** `pytest labs/lab-15-event-replay/test_solution.py` · work in `solution/replay_lab.py` using `harness.events.EventLog`.

## Learner tasks

1. `render(log)` — one line per event: `[tick] kind payload`.
2. `diff(one, two)` — semantic event-by-event differences (empty = identical).
3. `assert_identical(one, two)` — raises with a readable report on divergence.
4. `regression_guard(reference_log)` — returns a callable that fails when a new run's event signature matches the reference failure signature (the incident-to-test loop).

## Break step (mandatory)

Take the module-10 thrashing trace: 6 identical `tool_call`s. Encode its signature (kind sequence + repeated-arguments count ≥ 3) as the reference; then a *fixed* run (varied calls, error message changed) must pass the guard — and a reintroduced thrash must fail it.

## Assessment rubric

| Criterion | Pass requires |
| --- | --- |
| Replay rendering | ordered, complete, readable |
| Diff | data and ordering differences both caught |
| Regression guard | failure signature fails; healthy run passes |
