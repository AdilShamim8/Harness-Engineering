# Goose — architecture study

Open-source extensible AI agent; repository [aaif-goose/goose](https://github.com/aaif-goose/goose) (observed 2026-12-13: ~58k stars, Apache-2.0; moved from block/goose).

## Problem being solved
An extensible, locally-running agent beyond code: automation workflows via "recipes" and Mcp servers.

## Harness lens
- **Loop**: agent core with provider abstraction (model swapping is first-class).
- **Tools**: strong MCP orientation — most capabilities arrive as MCP servers (the boundary our Module 04 warns to treat as untrusted).
- **Permissions**: recipe definitions include permission hints; user confirmation for risky actions.
- **State**: session persistence and resume; recipes as declarative plans (Module 07 kin).

## Trade-offs
MCP-first extensibility maximizes ecosystem reuse but multiplies trust boundaries; recipes trade flexibility for auditability.

## What we borrow
The MCP trust-boundary analysis (Modules 04/08) and recipes as declarative plans.
