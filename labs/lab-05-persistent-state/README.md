# Lab 05 — Persistent state and checkpoint recovery

**Module:** [05 — State and memory](../../chapters/module-05/README.md) · **Level:** 2 · **Effort:** ~3 h

## Problem statement

Your agent is interrupted mid-task. In this lab you implement the state substrate that makes interruption survivable: persistent memory (kv store), checkpoints (context + pending steps), and event-derived state — then you prove recovery with a test that interrupts, resumes, and finishes.

## Setup

```bash
pytest labs/lab-05-persistent-state/test_solution.py
```

Work in `solution/state_lab.py` using MiniHarness components (`harness.state`, `harness.checkpoints`, `harness.events`).

## Learner tasks

1. `run_with_recovery(harness, spec, checkpoint_manager)` — run a task; on interruption (`interrupt_after`), capture a checkpoint (context + pending steps), save it, and return a report showing what survived.
2. `resume_from(checkpoint_manager, harness_factory)` — build a **fresh** harness (empty context), load the latest checkpoint, resume, and finish.
3. `MemoryBook` — persistent kv memory across sessions: write facts in session 1, read them in session 2 (from disk).
4. `audit(inventory, event_log)` — derive a summary from the event log and cross-check the inventory: any item marked passed without a matching `tool_result` event is flagged `UNVERIFIED`.

## Break step (mandatory)

`break_payload.py` resumes **without** the checkpoint — watch the fresh session redo work and collide with the half-applied first attempt (files from session 1 still exist). Then the same scenario with your `resume_from`: no duplicate work, task finishes. Write one sentence on what the difference costs in production (wasted spend + conflicting partial states).

## Failure injection (perform)

`--mode=liar`: an inventory where someone (an agent!) marked an item `passed` but the event log has no evidence. Your `audit` must catch it. This is the guard from Module 13, turned into a detector.

## Assessment rubric

| Criterion | Pass requires |
| --- | --- |
| Checkpoint round-trip | interrupt → capture → fresh harness resumes and finishes |
| Persistent memory | facts written in session 1 readable in session 2 from disk |
| Audit detector | unevidenced `passed` flagged |

## Further reading

[Module 05 lesson](../../chapters/module-05/lesson.md) · `harness/state.py`, `harness/checkpoints.py`, `harness/inventory.py`.
