# Module 01 — Harness engineering fundamentals

> **Core question:** What is the difference between a model, an agent, and a harness — and why do strong models still fail on real work?

| | |
| --- | --- |
| **Level** | 1 · Foundations |
| **Effort** | ~4 hours (reading 1 h · lesson 1 h · example 0.5 h · [Lab 01](../../labs/lab-01-minimal-agent-loop) 1.5 h) |
| **Prerequisites** | Comfortable reading Python; curiosity about how AI products actually ship |
| **Next** | [Module 02 — Agent loops and lifecycle](../module-02) |

## Learning objectives

By the end of this module you can:

1. Define *model*, *agent* and *harness*, and explain the formula **Agent = Model + Harness**.
2. Name the five harness subsystems and say what failure each one exists to prevent.
3. Explain why model quality does not transfer to task reliability, using documented evidence.
4. Tell harness engineering (AI agents) apart from electrical harnesses and classic test harnesses.
5. Run your first deterministic agent and read its event trace.

## Contents

- [lesson.md](lesson.md) — the full lesson (story, first principles, diagram, runnable example, failure scenario, trade-offs, security, mistakes)
- [examples/run_example.py](examples/run_example.py) — run it: `python chapters/module-01/examples/run_example.py`
- [quiz.md](quiz.md) — 10 active-recall questions with answers
- [interview-prep.md](interview-prep.md) — 8 interview questions with rubrics, provenance-labeled
- Hands-on: [Lab 01 — Minimal agent execution loop](../../labs/lab-01-minimal-agent-loop)

## The learning loop for this module

**Read** this lesson → **Do** the example → **Break** it in Lab 01's break step → **Perform** under the lab's failure injection → **Review** with the quiz and completion criteria.
