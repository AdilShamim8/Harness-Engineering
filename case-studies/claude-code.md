# Claude Code / Agent SDK — architecture study

Anthropic's terminal coding agent and the SDK behind it; quickstarts at [anthropics/claude-quickstarts](https://github.com/anthropics/claude-quickstarts) (observed 2026-12-13: ~22k stars, MIT). Grounded in the long-running-agents essay ([SOURCES.md #2](../research/SOURCES.md)) and public docs.

## Problem being solved
Long-running autonomous coding: multi-session feature work that survives interruption and context limits.

## Harness lens
- **Loop**: agent SDK loop with hooks between steps; session resumption as a product feature.
- **Tools**: Read/Write/Edit/Bash etc. with per-tool permission prompts (deny-by-default shaped UX).
- **State**: session logs, resumable sessions, CLAUDE.md as persistent repo memory (AGENTS.md-family pattern).
- **Lifecycle**: initializer-agent pattern — init script, JSON feature inventory (pass-only updates), progress file, session startup routine; "clean state" discipline.
- **Verification**: feature list criteria the agent may only flip false→true; human-style testing via browser automation (documented essay finding).

## Trade-offs documented publicly
JSON inventory over markdown (models rewrite prose); one feature per session against the context ceiling; open question: single generalist vs. specialized agents.

## What we borrow
The guarded inventory and session routine are the backbone of our Module 13 and Capstone C.
