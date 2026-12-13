# Lab 08 — Agent execution tracing

**Module:** [10 — Observability and debugging](../../chapters/module-10/README.md) · **Level:** 2 · **Effort:** ~2.5 h

## Problem statement

You cannot debug what you cannot see. You will build a tracing layer over MiniHarness's event log: an error taxonomy, a loop detector, per-turn token accounting, and a `diagnose(trace) -> report` that names the pathology from the events alone.

## Setup

```bash
pytest labs/lab-08-tracing/test_solution.py
```

Work in `solution/tracing.py` using `harness.events.EventLog`.

## Learner tasks

1. `taxonomy(log)` — counts per error class: schema rejections (in tool errors mentioning `must be`/`missing required`), transient (`429`/`timeout`), denials, budget exhaustions.
2. `loop_detector(log, threshold=3)` — group `tool_call` events by `(name, sorted-args)` signature; any signature ≥ threshold is a loop; return them with counts.
3. `token_trajectory(log)` — cumulative prompt tokens per `model_call` event (the compaction-pressure curve).
4. `diagnose(log)` — one paragraph: counts, loops found, token trend, and a first-line verdict chosen from: `healthy`, `loop pathology`, `budget starvation`, `permission wall`.

## Break step (mandatory)

`break_payload.py` produces two real traces by running MiniHarness agents: (1) a thrashing agent (identical failing calls), (2) an agent denied at every step by policy. Diagnose both **by hand first** (write your answer), then run your `diagnose` — where do you and your tool disagree? A disagreement means either your classifier or your reading is wrong; find out which.

## Failure injection (perform)

`--mode=compound`: a trace with a loop *and* budget exhaustion *and* one denial. Your `diagnose` must report all three, ranked by which failure the harness should fix first (loop > budget > denial — loops generate everything else).

## Assessment rubric

| Criterion | Pass requires |
| --- | --- |
| Taxonomy | correct class counts on mixed traces |
| Loop detection | signatures with counts, no false positives on varied calls |
| Token trajectory | monotone cumulative curve per model call |
| Diagnosis | correct verdict; compound traces report all problems, ranked |

## Further reading

[Module 10 lesson](../../chapters/module-10/lesson.md) · `harness/events.py`, `harness/replay.py`, `harness/state.py::derive_state`.
