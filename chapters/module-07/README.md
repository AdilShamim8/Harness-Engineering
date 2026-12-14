# Module 07 — Planning and orchestration

> **Core question:** How do planners, executors, retries, idempotency and dependency graphs turn a loop into a workflow?

| | |
| --- | --- |
| **Level** | 2 · Core engineering |
| **Effort** | ~6 hours (reading 1.5 h · example 1 h · [Lab 08](../../labs/lab-08-tracing) 3.5 h) |
| **Prerequisites** | [Module 06](../module-06) |
| **Next** | [Module 08 — Security and governance](../module-08) |

## Learning objectives

1. Decompose tasks into steps with explicit dependencies (a DAG, not vibes).
2. Separate planner from executor and test them independently.
3. Apply retries, backoff, timeouts and idempotency correctly.
4. Recover from partial failure: skip, escalate, or abort — as policy.

## Contents

- [lesson.md](lesson.md) — the full lesson
- [examples/run_example.py](examples/run_example.py) — a dependency graph under failure
- [examples/timeouts.py](examples/timeouts.py) — each timeout mechanism and what it really stops
- [quiz.md](quiz.md) — 10 questions
- [interview-prep.md](interview-prep.md) — 8 questions with rubrics
- Hands-on: [Lab 08](../../labs/lab-08-tracing)
