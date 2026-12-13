# LangGraph — architecture study

Graph-based agent orchestration; repository [langchain-ai/langgraph](https://github.com/langchain-ai/langgraph) (observed 2026-12-13: ~46k stars, MIT).

## Problem being solved
Agents as state machines: controllable, checkpointable, interruptible workflows.

## Harness lens
- **Loop**: explicit graph (nodes/edges) — the plan *is* the program (our Module 07's DAG, industrialized).
- **Tools**: integrations layer with typed tool calling.
- **Permissions**: interrupt-before-node pattern — approval gates as graph semantics (fail-closed in design).
- **State**: first-class checkpointing and time-travel (event sourcing, our ADR-003).
- **Verification**: human-in-the-loop interrupts; evaluation via LangSmith-class tracing.

## Trade-offs
Graph rigor buys auditability and resumability at the cost of upfront modeling; free-form loops are cheaper to start.

## What we borrow
Interrupt-as-gate semantics (Module 08); checkpointed state machines (Modules 05/07).
