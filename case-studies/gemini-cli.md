# Gemini CLI — architecture study

Google's open-source terminal agent; repository [google-gemini/gemini-cli](https://github.com/google-gemini/gemini-cli) (observed 2026-12-13: ~110k stars, Apache-2.0).

## Problem being solved
A free-tier-friendly terminal agent for coding and automation over local repos.

## Harness lens
- **Loop**: REPL + non-interactive modes; extensions/subagents for decomposition.
- **Tools**: shell, file edits, web fetch; MCP client support for external tools.
- **Permissions**: workspace file-access prompts; sandbox options (Docker-based isolation available).
- **Context**: GEMINI.md as the AGENTS.md-family repo memory file (hierarchical contexts).
- **State**: session checkpointing/resume (productized in public docs).

## Trade-offs
Opt-in sandboxing trades friction for safety — the classic usability-vs-boundary tension our Module 08 discusses.

## What we borrow
Hierarchical context files; extension model as the skills pattern (Module 04).
