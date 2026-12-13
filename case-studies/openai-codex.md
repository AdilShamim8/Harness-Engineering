# OpenAI Codex (CLI) — architecture study

Open-source coding agent CLI; repository [openai/codex](https://github.com/openai/codex) (observed 2026-12-13: ~138k stars, Apache-2.0). Public documentation and the harness-engineering essay ([SOURCES.md #1](../research/SOURCES.md)) ground this study.

## Problem being solved
A coding agent that runs safely on user machines and in the cloud: read/edit code, run commands, iterate with verification.

## Harness lens
- **Loop**: single-agent, long-running; essay documents 6+ hour runs with per-worktree bootable apps.
- **Tools**: curated (shell, apply-patch file edits) rather than raw; AGENTS.md steers usage per repository.
- **Permissions**: sandboxed execution; the CLI surfaces approvals for unsafe actions (public docs).
- **Context**: AGENTS.md as a ~100-line map; progressive disclosure into docs trees.
- **State**: git worktrees per session — clean state, auditable diffs.
- **Feedback**: custom linters whose errors inject remediation steps; ephemeral local observability the agent itself queries.

## Trade-offs documented publicly
Invariant enforcement (layers, linters) over implementations; agent-to-agent review loops ("corrections are cheap, waiting is expensive"); tech-debt "garbage collection" runs. The team itself warns results "should not be assumed to generalize".

## What we borrow
AGENTS.md-as-map; per-worktree isolation; sensors that teach the next attempt (Module 03/09/10).
