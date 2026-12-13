# Module 05 — State and memory

> **Core question:** How do checkpoints, event sourcing and session handoffs let an agent survive interruption?

| | |
| --- | --- |
| **Level** | 2 · Core engineering |
| **Effort** | ~6 hours (reading 1.5 h · example 1 h · [Lab 06](../../labs/lab-06-safe-file-editing) 4.5 h) |
| **Prerequisites** | [Module 04](../module-04) |
| **Next** | [Module 06 — Execution environments](../module-06) |

## Learning objectives

1. Distinguish short-term state, persistent memory and derived state.
2. Explain event sourcing and why the event log is the source of truth.
3. Build checkpoints and resumability; run a crash-and-resume cycle yourself.
4. Handle context resets and session handoffs deliberately.

## Contents

- [lesson.md](lesson.md) — the full lesson
- [examples/run_example.py](examples/run_example.py) — checkpoint, crash, resume — live
- [quiz.md](quiz.md) — 10 questions
- [interview-prep.md](interview-prep.md) — 8 questions with rubrics
- Hands-on: [Lab 06](../../labs/lab-06-safe-file-editing) and [Lab 10](../../labs/lab-10-session-handoff)
