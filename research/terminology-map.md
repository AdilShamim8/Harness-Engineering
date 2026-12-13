# Terminology map — the adjacent disciplines, precisely

"Harness engineering" sits in a cluster of terms that are often conflated. This map draws the boundaries we use across the curriculum, the glossary and the website. Where a boundary is genuinely fuzzy, we say so.

```mermaid
flowchart TB
    SD[AI system design<br/>whole-product architecture] --> AE[Agent engineering<br/>building agents as systems]
    AE --> HE[Harness engineering<br/>the runtime around the model]
    AE --> PE2[Eval engineering<br/>measuring agent quality]
    HE --> CE[Context engineering<br/>what the model sees]
    HE --> TE[Tool / MCP layer<br/>what the model can do]
    HE --> SEC[Sandboxing & policy<br/>what the model may do]
    HE --> OPS[Observability<br/>what happened and why]
    PE[Prompt engineering<br/>crafting single prompts] -.one input, not a system.-> CE
    AI[AI infrastructure<br/>serving, GPUs, scaling] -.hosts all of it.-> AE
```

## The definitions

| Discipline | Definition | Owns | Does not own |
| --- | --- | --- | --- |
| **Prompt engineering** | Crafting single model inputs for quality | one prompt's wording, structure, examples | persistence, tools, verification, state |
| **Context engineering** | Designing *everything* the model sees per call | retrieval, compaction, context budgets, instruction hierarchy | tool execution, sandboxing |
| **Harness engineering** | Building the runtime around a model so its work is reliable | agent loop, tools, permissions, state, verification, observability, recovery | the model itself, product architecture |
| **Agent engineering** | Building agents as complete systems: harness + product integration + ops | orchestration across agents, deployment, user experience | model training |
| **Evaluation engineering** | Measuring agent/harness quality | benchmarks, judges, calibration, regression suites | runtime mechanics |
| **AI infrastructure** | Serving models at scale | GPUs, schedulers, inference servers, control planes | agent-level logic |

**Memory hook:** prompt engineering optimizes *one input*; context engineering optimizes *one call*; harness engineering optimizes *one task*; agent engineering optimizes *one product*; AI system design optimizes *the whole system*.

## Not to be confused with (wrong-sense disambiguation)

- **Electrical wiring harness** — bundles of wires in vehicles/aircraft. Completely unrelated; a pure name collision. Search engine note: add "AI agent" or "LLM" to queries.
- **Test harness (classic software)** — scaffolding that runs code under test (e.g., JUnit). *Related but distinct*: an AI agent harness also includes tests and verification, but the "thing under test" is a stochastic model-driven process, so the harness must also manage context, permissions and state — responsibilities a classic test harness never had.
- **Data harness** — tooling for data pipelines. Unrelated.

## The canonical formula

From Böckeler (see [SOURCES.md](SOURCES.md)):

> **Agent = Model + Harness**

The model is bought or downloaded; the harness is engineered. Everything in this repository is about the right-hand side of the equation.
