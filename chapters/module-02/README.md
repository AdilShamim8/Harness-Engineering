# Module 02 — Agent loops and lifecycle

> **Core question:** How does a turn actually work — model call, tool call, observation, termination — and what can go wrong?

| | |
| --- | --- |
| **Level** | 1 · Foundations |
| **Effort** | ~5 hours (reading 1.5 h · example 1 h · [Lab 02](../../labs/lab-02-typed-tool-calling) 2.5 h) |
| **Prerequisites** | [Module 01](../module-01) |
| **Next** | [Module 03 — Specifications and context](../module-03) |

## Learning objectives

1. Trace one full turn of an agent loop and name every stage.
2. Explain termination conditions beyond "the model stopped" — budgets, criteria, interruption.
3. Describe asynchronous execution, cancellation and structured outputs at a design level.
4. Recognize loop pathologies: thrashing, tool ping-pong, budget exhaustion, non-termination.
5. Read and write an event log as the ground truth of a run.

## Contents

- [lesson.md](lesson.md) — the full lesson
- [examples/run_example.py](examples/run_example.py) — `python chapters/module-02/examples/run_example.py`
- [quiz.md](quiz.md) — 10 active-recall questions
- [interview-prep.md](interview-prep.md) — 8 questions with rubrics
- Hands-on: [Lab 02 — Typed tool calling](../../labs/lab-02-typed-tool-calling) (builds the loop yourself)
