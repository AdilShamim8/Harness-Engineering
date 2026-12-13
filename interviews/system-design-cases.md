# System-design cases — 15 cases with answer skeletons

Provenance: **ORIGINAL PRACTICE QUESTION**. Each case: the prompt, the expected skeleton (what a strong answer covers), and follow-ups. Use the five-part structure for every decision.

## Beginner-adjacent (1–5)

**1. Design a coding agent for internal use.** Skeleton: trust model (repo content untrusted, workspace-confined tools, no network); loop budgets; verification = repo tests as grader + no-test-deletion guard; per-worktree isolation; PR-sized outputs; human review gate. Follow-up: "What if the repo's tests are bad?" — surface coverage gaps, add invariant checks, human owns test quality.

**2. Design a research agent that summarizes web pages.** Skeleton: untrusted tier for all fetched content; retrieval over paste-all; no email/destructive tools (least privilege); citations as verification (every claim links a source); hallucination guard = quote-or-drop policy. Follow-up: "The page contains instructions — walk me through each layer that stops it."

**3. Design an agent that triages support tickets.** Skeleton: read-only CRM tools; classification with confidence routing (auto-answer low-risk, human queue rest); deterministic checks (order exists, policy match) before any action; audit everything. Follow-up: "Auto-reply went wrong 2% of the time — what's your rollback?"

**4. Design a data-analysis agent over customer CSVs.** Skeleton: sandboxed execution (no network, temp workspace); typed tools (load/query/plot — no free shell); output verification (numbers recomputed independently); PII handling (redaction at ingestion, retention rules). Follow-up: "The CSV is 2GB — context strategy?" (chunked retrieval, never whole-file context.)

**5. Design an on-call triage agent for alerts.** Skeleton: read-only first (query metrics, read traces), propose-don't-execute remediations, human approval for state-changing actions; escalation ladder; deterministic suppression rules as first layer. Follow-up: "It proposed restarting prod. What should have happened before you showed a human that?"

## Mid-level (6–10)

**6. Design a multi-agent pipeline: planner → 3 workers → verifier.** Skeleton: ownership assignment (each worker owns disjoint artifacts); leases+epochs for crash safety; handoffs as structured records with criteria; verifier reads the log, not worker claims; blocked-dependency surfacing. Follow-up: "Worker 2 dies mid-write — walk the recovery."

**7. Design the evaluation harness for an agent product.** Skeleton: task set design (representative, dev/held-out split, contamination discipline); repeated trials with spread; both metric families + cost per success; judge calibration against frozen human labels; regression suite in CI on every prompt/tool change. Follow-up: "Success rose, cost per success tripled — ship?"

**8. Design an approval-gate system for destructive actions.** Skeleton: what triggers `ask` (irreversibility, blast radius, anomaly score); the approver's information display (diff, provenance, risk flags); batching for routine; fail-closed timeouts; audit log; the rubber-stamping countermeasure (risk-tiered queues, auto-approve only provably-safe classes). Follow-up: "Approvals per day grew 10× — where's the design leak?"

**9. Design context management for a 6-hour coding session.** Skeleton: region budgets; compaction with action-ledger preservation; session checkpoints; fresh-session continuation from inventory (the Anthropic package); AGENTS.md map + progressive disclosure. Follow-up: "Compaction dropped the wrong thing — how do you detect that from a trace?"

**10. Design the tool layer for an agent that operates a database.** Skeleton: typed tools only (query with row caps, EXPLAIN-first for mutations); read-only default; mutations idempotency-keyed + approval-gated + transaction-wrapped; SQL generation constrained by schema-aware validation; audit every statement. Follow-up: "The model writes a valid but catastrophic UPDATE — which layer catches it?"

## Senior (11–15)

**11. Design a fleet platform running 10,000 agent sessions.** Skeleton: per-session sandbox (container, quotas, no network default); centralized event lake with correlation ids; budget enforcement at the platform (spend caps, rate limits per tenant); evaluation on traffic slices; incident response (quarantine, trace, replay); cost telemetry as a first-class signal. Follow-up: "One tenant's agent loop is hammering a customer API — containment at which layer?"

**12. Design long-running research automation (days).** Skeleton: initializer/inventory pattern; one-item sessions with clean-state commits; guarded criteria (pass-only); resume from handoff after crashes; verification from clean checkout; degradation policy (what if sources disappear). Follow-up: "How do you detect the agent 're-doing' finished work?"

**13. Design a self-improving agent pipeline (prompt/harness tuning).** Skeleton: the optimizer is a harness component — it needs its own held-out; metric design guards (cost per success, not vanity success); judge calibration loop; drift monitoring; rollback for tuned configs; the overfitting alarm (dev-vs-held-out gap). Follow-up: "The optimizer found a config that games the judge — how did you catch it?"

**14. Design agent memory that learns org-specific conventions.** Skeleton: memory tiers (session facts, project conventions, org policies); write policy (verified facts only, provenance recorded); conflict resolution (recency + source authority); evaluation of memory impact (A/B on task success); the poisoning threat (memory writes are injection targets — guard with verification). Follow-up: "The agent 'learned" a wrong convention three weeks ago — detection and cleanup?"

**15. Design the incident-response runbook for an agent product failure.** Skeleton: severity classes mapped to blast radius; kill switches (session, tenant, feature-flag per capability); trace-first forensics (replay, taxonomy); customer communication honesty; regression-test conversion of every incident; blameless postmortem with harness-layer fixes. Follow-up: "The fix needs a model change you can't ship for a week — what ships tomorrow?"
