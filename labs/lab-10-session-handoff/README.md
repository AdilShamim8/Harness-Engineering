# Lab 10 — Long-running agent session handoff

**Module:** [13 — Long-running agents](../../chapters/module-13/README.md) · **Level:** 4 · **Effort:** ~2.5 h

## Problem statement

Session 1 ends; session 2 begins with no memory. You will implement the full handoff package — guarded inventory, progress record, next step — and the session startup routine, then prove a fresh session continues instead of restarting.

## Setup

```bash
pytest labs/lab-10-session-handoff/test_solution.py
```

Work in `solution/handoff_lab.py` using `harness.inventory` (`TaskInventory`, `InventoryItem`, `Handoff`).

## Learner tasks

1. `initializer(inventory_path, features)` — build the guarded inventory (all `todo`).
2. `run_session(inventory, progress_path, item_id, verify_fn)` — the startup routine: check ground truth (read progress file), pick the item, verify it (using `verify_fn`), update status `false→true` only, append a progress note with evidence.
3. `handoff_package(inventory, progress_path)` — the `Handoff` record: summary of statuses, the next unfinished item, evidence pointers.
4. `resume_session(inventory, handoff)` — a fresh session *must* continue from `handoff.next_step`, not item 1.

## Break step (mandatory)

`break_payload.py` runs two sessions *without* the startup routine: session 2 re-does session 1's passed item (duplicate work) and — worse — tries to mark the same item passed twice (double evidence). Then run with your routine: zero duplicate work. Write one sentence about what the routine's "read ground truth first" step buys.

## Failure injection (perform)

`--mode=weaken`: session 2 tries `update_status(item, "todo")` on a passed item, then tries to add a *new easier* item to replace a hard one. The inventory guard rejects both. Explain the difference between these two attacks (reset vs. replace) and what each would hide.

## Assessment rubric

| Criterion | Pass requires |
| --- | --- |
| Guarded statuses | reset and weaken attacks rejected |
| Startup routine | no duplicate work across sessions |
| Handoff package | next step derived, not hardcoded |
| Progress evidence | notes carry the verification evidence |

## Further reading

[Module 13 lesson](../../chapters/module-13/lesson.md) · `harness/inventory.py` · Anthropic's essay ([SOURCES.md #2](../../research/SOURCES.md)).
