# Module 08 — Security and governance

> **Core question:** How do prompt injection, untrusted tool output and over-privileged tools break agents — and how do you defend?

| | |
| --- | --- |
| **Level** | 3 · Production engineering |
| **Effort** | ~6 hours (reading 2 h · example 1 h · [Lab 13](../../labs/lab-13-prompt-injection-defense) 3 h) |
| **Prerequisites** | [Module 07](../module-07) |
| **Next** | [Module 09 — Evaluation and verification](../module-09) |

## Learning objectives

1. Build a threat model for an agent: attacker, payload, channel, target.
2. Defend against prompt injection in layers — structure, permissions, gates, escalation.
3. Apply least privilege concretely: deny-by-default policies, argument constraints, secrets hygiene.
4. Design approval gates and human escalation paths that actually get used.

## Contents

- [lesson.md](lesson.md) — the full lesson
- [examples/run_example.py](examples/run_example.py) — a harmless injection attack, defended in layers
- [quiz.md](quiz.md) — 10 questions
- [interview-prep.md](interview-prep.md) — 8 questions with rubrics
- Hands-on: [Lab 13 — Prompt injection defense](../../labs/lab-13-prompt-injection-defense)
