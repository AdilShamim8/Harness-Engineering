# Lab 11 — Concurrent tool execution

**Module:** [11 — Distributed systems](../../chapters/module-11/README.md) · **Level:** 3 · **Effort:** ~2.5 h

## Problem statement

Independent tool calls should run in parallel — without racing on shared state and with deterministic result ordering (traces stay testable). You will build a bounded parallel executor with per-key serialization and prove no lost updates.

**Setup:** `pytest labs/lab-11-concurrent-tools/test_solution.py` · work in `solution/parallel.py`.

## Learner tasks

1. `execute_parallel(calls, workers=4)` — `ThreadPoolExecutor`, results returned **in call order** regardless of completion order.
2. Per-key serialization: calls sharing a `key` run one-at-a-time (a lock per key) — no interleaving on the same artifact.
3. One failure does not sink the batch: failed calls return error results; others complete.
4. Order determinism: two identical runs produce identical result sequences.

## Break step (mandatory)

`break_payload.py` races two "agents" on a shared counter without per-key serialization — watch lost updates (counts < expected), then fix with your per-key locks and re-run: zero lost.

## Assessment rubric

| Criterion | Pass requires |
| --- | --- |
| Order determinism | results in call order; identical runs identical |
| Per-key serialization | shared-key calls never interleave |
| Partial failure | failures isolated, batch completes |
