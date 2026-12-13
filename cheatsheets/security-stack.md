# Security defense stack — cheatsheet

1. Instruction hierarchy (structural, necessary-not-sufficient)
2. Least privilege — deny by default; tools scoped by argument constraints
3. Approval gates on irreversible actions (fail-closed timeout)
4. Sandbox + egress allowlist
5. Verification from artifacts
6. Audit everything (replayable)
7. Secrets: task-scoped, never in prompts/logs unredacted

**Robustness:** capability removal > gates > prompting > blocklists.
**Pivot rule:** blocking one route != closing the capability — enumerate channels (writes, commits, webhooks).
**Threat model:** attacker / channel / payload / capability / target / defender.
