# OpenAI Agents SDK (Python) — architecture study

Lightweight multi-agent SDK; repository [openai/openai-agents-python](https://github.com/openai/openai-agents-python) (observed 2026-12-13: ~31k stars, MIT).

## Problem being solved
Minimal primitives: agents, handoffs, guardrails — multi-agent without a framework.

## Harness lens
- **Loop**: agent run loop with tracing built in (spans first).
- **Tools**: function tools from typed signatures (schema from code).
- **Permissions**: guardrails as first-class primitives — validation and human-escalation hooks around the loop (our Module 08 gates).
- **State**: handoff objects transfer agent + context — our Module 11's structured handoff, productized.
- **Verification**: guardrails run in parallel with the loop; input/output validation.

## Trade-offs
Handoffs centralize control flow cleanly but add a broker (our Module 11 coordinator discussion); minimalism keeps internals legible.

## What we borrow
Guardrail placement (before/after the loop) and handoff-as-data.
