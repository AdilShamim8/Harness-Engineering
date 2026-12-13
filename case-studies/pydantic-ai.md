# Pydantic AI — architecture study

Type-safe agent framework; repository [pydantic/pydantic-ai](https://github.com/pydantic/pydantic-ai) (observed 2026-12-13: ~22k stars, MIT).

## Problem being solved
Agent development with the type-checking ergonomics Pydantic users expect.

## Harness lens
- **Loop**: graph/agent abstractions with typed outputs as first-class design.
- **Tools**: tools defined as typed Python functions — schema generation and validation automatic (our Module 04, productized).
- **Permissions**: dependency-injected run context for policy/state — the seam where gates go.
- **Context**: structured result validation replaces hope-as-parsing.
- **State**: durable execution support and session persistence in the framework.

## Trade-offs
Type rigor catches schema bugs but constrains free-form behavior; framework boundaries trade transparency for ergonomics.

## What we borrow
Typed tools end-to-end (our `harness/tools.py` mirrors the philosophy in stdlib-only form).
