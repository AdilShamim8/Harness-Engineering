# Lab 14 — Multi-agent coordination

**Module:** [11 — Distributed systems](../../chapters/module-11/README.md) · **Level:** 3 · **Effort:** ~3 h

## Problem statement

Two agents, one shared artifact store. Without coordination: lost updates, split-brain, orphans. You will build ownership assignment with leases and epochs — conflicts made *impossible*, not resolved — and a coordinator restart that invalidates stale claims atomically.

**Setup:** `pytest labs/lab-14-multi-agent-coordination/test_solution.py` · work in `solution/coordinator.py`.

## Learner tasks

1. `Coordinator.assign(resource, agent)` — one owner per resource per epoch; conflicting claims rejected.
2. `restart()` — epoch bump; all existing claims become stale.
3. `AgentWork.run(resource, write_fn)` — accepts an assignment (only if owner+epoch match), performs the write, or is rejected (`stale claim`).
4. `reconcile()` — after restart, orphaned resources (no valid owner) are reassigned; stale-epoch work is discarded safely.

## Break step (mandatory)

Two agents both claim `tests/` in the same epoch — the second must be rejected. Then restart the coordinator: the first agent's pre-restart claim must be rejected by `AgentWork.run` (`stale claim`), and `reconcile` reassigns. Write one sentence per failure mode you prevented: lost update, split-brain, orphaned work.

## Assessment rubric

| Criterion | Pass requires |
| --- | --- |
| Single owner per epoch | duplicate claim rejected |
| Epoch invalidation | pre-restart claims stale after restart |
| Reconciliation | orphans reassigned; no duplicate execution |
