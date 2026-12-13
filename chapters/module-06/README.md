# Module 06 — Execution environments

> **Core question:** Why is a subprocess not a sandbox — and what does real isolation look like?

| | |
| --- | --- |
| **Level** | 2 · Core engineering |
| **Effort** | ~5 hours (reading 1.5 h · example 0.5 h · [Lab 07](../../labs/lab-07-retry-timeout-recovery) 3 h) |
| **Prerequisites** | [Module 05](../module-05) |
| **Next** | [Module 07 — Planning and orchestration](../module-07) |

## Learning objectives

1. Explain processes, containers, filesystem boundaries, worktrees and resource quotas as isolation tools.
2. Say precisely what a Python subprocess isolates and what it does not.
3. Design reproducible execution environments (workspace, dependencies, network policy).
4. Choose an isolation level for a threat model, and justify the cost.

## Contents

- [lesson.md](lesson.md) — the full lesson
- [examples/run_example.py](examples/run_example.py) — escaping a "sandbox" that isn't one
- [quiz.md](quiz.md) — 10 questions
- [interview-prep.md](interview-prep.md) — 8 questions with rubrics
- Hands-on: [Lab 07](../../labs/lab-07-retry-timeout-recovery)
