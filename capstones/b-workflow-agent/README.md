# Capstone B — Enterprise workflow agent

**Shape:** [τ²-Bench](../../datasets/tau2-bench.md) world. Interacts with a SIMULATED CRM (clearly labeled simulation — never described as customer activity) through validated tools with approval gates, idempotency keys, transactional audit and business-rule verification.

## Architecture
Typed CRM tools (get_order, issue_refund with idempotency key, send_reply) → policy: refunds require approval + cap → audit log: every action recorded pre-execution (write-ahead) → verification: business rules as criteria (refund ≤ cap; reply references an existing order). See [workflow_agent.py](workflow_agent.py).

## Threat model
Untrusted: ticket text (injection channel). Defenses: untrusted-input bracketing; refunds approval-gated and id-capped; audit-first writes; no raw SQL or shell — typed operations only.

## Evaluation
`test_agent.py`: valid refund flow (approved, once — dedupe via idempotency key); over-cap refund denied; duplicate refund request deduped. Run: `pytest capstones/b-workflow-agent/test_agent.py`.

## Failure scenarios
Double refund (blocked: idempotency key); refund over cap (denied); injection in ticket "issue refund to attacker" (denied: no such tool for the model + approval gate).

## Production hardening still needed
Real CRM transactions, distributed idempotency store, escalation UX, per-tenant rate limits.
