# Capstone C — Long-running autonomous research agent

**Shape:** [Anthropic long-running pattern](../../case-studies/claude-code.md). Works on permitted research tasks across sessions: collects sources, persists progress, resumes after interruption, produces a verified report.

## Architecture
Initializer session (task inventory + progress record + first commit-equivalent snapshot) → work sessions (startup routine: ground truth → one item → verify → guarded status update → clean state) → handoff package → verification from artifacts. See [research_agent.py](research_agent.py).

## Threat model
Untrusted: collected source content (injection channel — bracketed, never executed). Guarded: inventory (pass-only updates; passed is final). Persistent state is validated at session start (no trusting stale claims).

## Evaluation
`test_agent.py`: two sessions complete an inventory with zero duplicate work; weakening attempt rejected; interruption mid-inventory resumed from handoff, not restarted. Run: `pytest capstones/c-research-agent/test_agent.py`.

## Failure scenarios
Session crash after item 1 (resumed from inventory); agent tries to reset a passed item (rejected); agent adds an easier replacement item (rejected duplicate id).

## Production hardening still needed
Real source collection (network, sandboxed), model-based summarization with determinism trade-offs, multi-day lease/epoch coordination for parallel researchers.
