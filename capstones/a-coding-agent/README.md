# Capstone A — Reliable coding agent

**Shape:** [SWE-agent](../../case-studies/swe-agent.md). Accepts a task, works in a restricted workspace, proposes changes, runs verification, produces an auditable report.

## Architecture
MiniHarness stack: typed file tools (sandboxed, traversal-proof) → deny-by-default policy (writes gated under task scope) → artifact criteria (file exists + tests pass) → event log → replayable report. See [coding_agent.py](coding_agent.py).

## Threat model
Untrusted: the code being edited (may contain injection in comments/issues). Defenses: workspace confinement, argument-constrained writes, no network tools, criteria in code (agent cannot see or edit).

## Evaluation
`test_agent.py`: honest path verified; liar (claims without writing) rejected; out-of-scope write denied. Run: `pytest capstones/a-coding-agent/test_agent.py`.

## Failure scenarios
Deleted test to fake green (caught: file-exists criteria); path traversal (blocked by sandbox); out-of-scope write (denied by policy).

## Production hardening still needed
Real container isolation (our sandbox is a policy boundary — see Module 06), hosted model with retry budgets, PR-sized task decomposition, human review gate before merge.
