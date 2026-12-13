# Module 09 — Evaluation and verification

> **Core question:** How do you prove an agent works — deterministic checks, LLM judges, benchmark design, leakage?

| | |
| --- | --- |
| **Level** | 3 · Production engineering |
| **Effort** | ~6 hours (reading 2 h · example 1 h · [Lab 09](../../labs/lab-09-deterministic-verification) 3 h) |
| **Prerequisites** | [Module 08](../module-08) |
| **Next** | [Module 10 — Observability and debugging](../module-10) |

## Learning objectives

1. Build verification into the loop: artifact-based criteria, regression suites, held-out sets.
2. Use LLM judges knowingly: calibration, instability, judge-choice sensitivity.
3. Design small benchmarks without fooling yourself: contamination, repeated trials, uncertainty.
4. Report results honestly: pass rates, pass@k, cost per successful task.

## Contents

- [lesson.md](lesson.md) — the full lesson
- [examples/run_example.py](examples/run_example.py) — judge instability, demonstrated
- [quiz.md](quiz.md) — 10 questions
- [interview-prep.md](interview-prep.md) — 8 questions with rubrics
- Hands-on: [Lab 09](../../labs/lab-09-deterministic-verification), [Lab 16](../../labs/lab-16-regression-eval)
