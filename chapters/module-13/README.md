# Module 13 — Long-running agents

> **Core question:** How do initializer agents, task inventories, progress records and session routines sustain work across days?

| | |
| --- | --- |
| **Level** | 4 · Advanced engineering |
| **Effort** | ~5 hours (reading 1.5 h · example 1 h · [Lab 10](../../labs/lab-10-session-handoff) 2.5 h) |
| **Prerequisites** | [Module 12](../module-12) |
| **Next** | [Module 14 — Research and harness optimization](../module-14) |

## Learning objectives

1. Design the initializer-agent pattern: setup script, inventory, first commit.
2. Run disciplined sessions: startup routine, single-item progress, clean-state discipline.
3. Counter one-shotting, premature victory and untested completions across sessions.
4. Define completion criteria for multi-day work that survive context resets.

## Contents

- [lesson.md](lesson.md) — the full lesson
- [examples/run_example.py](examples/run_example.py) — two sessions, one task inventory, a handoff
- [quiz.md](quiz.md) — 10 questions
- [interview-prep.md](interview-prep.md) — 8 questions with rubrics
- Hands-on: [Lab 10 — Session handoff](../../labs/lab-10-session-handoff), [Capstone C](../../capstones/c-research-agent/README.md)
