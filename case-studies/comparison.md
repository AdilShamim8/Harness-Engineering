# Cross-cutting comparison

Metadata observed 2026-12-13 (GitHub API; see [research/data](../research/data/)). Rows reflect public documentation at that date.

| System | Loop shape | Tool discipline | Isolation | State/audit | Differentiator |
| --- | --- | --- | --- | --- | --- |
| Codex CLI | long single-agent | curated + AGENTS.md | sandbox + worktrees | git + linter feedback | invariants over implementations |
| Claude Code | session-choreographed | typed tools + gates | container options | guarded inventory + progress | long-running discipline |
| OpenHands | event stream | runtime + browser | container/session | full event audit | event log as spine |
| Gemini CLI | REPL + subagents | shell + MCP | opt-in sandbox | session resume | hierarchical context files |
| Goose | provider-abstract core | MCP-first | local + confirmations | sessions + recipes | ecosystem via MCP |
| Aider | conversational | edit formats | git as boundary | git history | context economics (repo map) |
| SWE-agent | bounded ACI | narrow by design | container per issue | git checkpoints | execution as grader |
| Pydantic AI | typed graph/agent | typed functions | DI context | durable execution | type safety end-to-end |
| LangGraph | explicit graph | integrations | interrupt semantics | checkpointing/time-travel | orchestration as state machine |
| Agents SDK | run loop + handoffs | function tools | guardrails | tracing spans | minimal multi-agent primitives |

**Convergences (what everyone ships):** typed tools; some form of repo-instruction file; git-based audit; session resumption; gates around risky actions. **Divergences:** where verification lives (tests, guardrails, judges); single long agent vs. choreographed sessions vs. graph; how much isolation is default vs. opt-in.

These ten rows are the Module 15 capstone design space in one table.
