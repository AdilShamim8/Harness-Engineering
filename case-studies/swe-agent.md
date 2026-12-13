# SWE-agent — architecture study

Research-born agent that resolves GitHub issues; repository [SWE-agent/SWE-agent](https://github.com/SWE-agent/SWE-agent) (observed 2026-12-13: ~21k stars, MIT; moved from princeton-nlp).

## Problem being solved
Autonomous issue resolution measured on SWE-bench — reliability engineering for evaluation, from day one.

## Harness lens
- **Loop**: bounded agent-computer interface (ACI): a small, curated tool set (search, view, edit, run) — raw shells thrash.
- **Tools**: intentionally narrow; every tool's feedback text is engineered for the model.
- **Permissions**: containerized per-issue environments; the benchmark harness enforces the boundary.
- **State**: per-issue workspaces; git checkpoints between steps.
- **Verification**: the repo's own tests decide resolution — execution as the grader (our Module 09's ideal).

## Trade-offs
The ACI restricts expressiveness for reliability — the Module 04 argument in research form.

## What we borrow
Curated tool surfaces (Module 04); test-execution-as-grader (Module 09, Lab 09).
