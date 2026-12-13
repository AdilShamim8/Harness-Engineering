# Lab 16 — Regression evaluation and harness comparison

**Module:** [09 + 14](../../chapters/module-09/README.md) · **Level:** 4 · **Effort:** ~3 h

## Problem statement

A prompt tweak "improved" the demo — did it break anything else? You will build a regression suite: run configs × tasks × trials, compare against a baseline, and catch both improvements and silent breakage, with results regenerable from raw data.

**Setup:** `pytest labs/lab-16-regression-eval/test_solution.py` · work in `solution/regression.py` using `harness.evalrun` and MiniHarness agents.

## Learner tasks

1. Build two configs: `baseline` and `tweaked` (a policy change, a criteria addition — your choice).
2. Run both on a small suite (2 task shapes × 3 trials) via `EvaluationRunner`.
3. `compare(reports)` — per-config table: success rate, reliability, tokens, cost per success; plus a per-task flip list (tasks that changed outcome).
4. Verdict discipline: overlapping uncertainty = "no significant difference", not a winner.

## Break step (mandatory)

Craft a tweak that improves one task shape and *breaks* the other (e.g., a stricter policy). Your `compare` must show both directions — the improvement and the regression — in the flip list. Report the honest verdict.

## Assessment rubric

| Criterion | Pass requires |
| --- | --- |
| Both metric families | success/reliability + tokens/cost per success |
| Flip detection | per-task outcome changes listed both directions |
| Honest verdict | tie reported as tie |
