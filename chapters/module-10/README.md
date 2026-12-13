# Module 10 — Observability and debugging

> **Core question:** How do traces, metrics, token accounting and replay make agent failures diagnosable?

| | |
| --- | --- |
| **Level** | 3 · Production engineering |
| **Effort** | ~5 hours (reading 1.5 h · example 1 h · [Lab 08](../../labs/lab-08-tracing) 2.5 h) |
| **Prerequisites** | [Module 09](../module-09) |
| **Next** | [Module 11 — Distributed and multi-agent systems](../module-11) |

## Learning objectives

1. Design structured logs and traces for agents (events, spans, correlations).
2. Build the metric set that answers production questions: tokens, latency, error taxonomy.
3. Debug from traces: session replay, root-cause analysis, log diffing.
4. Explain what OpenTelemetry-style instrumentation looks like for agent harnesses.

## Contents

- [lesson.md](lesson.md) — the full lesson
- [examples/run_example.py](examples/run_example.py) — debugging a real failure from its trace
- [quiz.md](quiz.md) — 10 questions
- [interview-prep.md](interview-prep.md) — 8 questions with rubrics
- Hands-on: [Lab 08](../../labs/lab-08-tracing), [Lab 15](../../labs/lab-15-event-replay)
