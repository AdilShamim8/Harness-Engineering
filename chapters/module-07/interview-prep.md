# Module 07 — interview prep

Provenance: **ORIGINAL PRACTICE QUESTION** unless noted.

---

**Q1.** *(planning/orchestration · mid · medium)* "Design the workflow for: agent generates a weekly report from three APIs and emails it. Include failure handling."

**Expected answer:** Plan as DAG (fetch_a, fetch_b, fetch_c → build_report → email); email is non-idempotent, critical, approval-gated, and ordered last (only after report build succeeds); fetches are idempotent with retry+backoff; upstream failures abort before email; skipped/blocked steps surface in the report and in verification criteria ("report contains all three sections").

**Rubric:** 3 = DAG + idempotency-aware retries + email ordering + failure routing; 2 = "retry and email"; 1 = ad-hoc loop.
**Follow-up:** "Two of three APIs succeed and one is down for hours. What ships?" (Policy question: partial report, flagged, requires explicit acceptance — never silently missing data.)

---

**Q2.** *(planning/orchestration · senior · hard)* "When is a model-driven planner worth its costs?"

**Expected answer:** When task shapes are novel or vary too much for templates; the costs are non-determinism (testability loss), spend per step, and unsafe plans (validation required). Hybrid: template for known 80%, model-planner with validation for the rest. Also note: model planners make *reproducibility* of experiments harder (Module 14).

**Rubric:** 3 = costs enumerated + hybrid stance + validation requirement; 2 = "models are smarter"; 1 = unqualified endorsement.

---

**Q3.** *(retries/idempotency · mid · easy)* "A retry caused a duplicate payment. Walk me through everything that was wrong."

**Expected answer:** The payment tool was (wrongly) marked idempotent OR retries weren't gated on idempotency; the fix stack: idempotency keys (client-generated key, server dedupe), non-idempotent marking on side-effecting tools, no automatic retry for them, approval gate for payments, and monitoring duplicate-rate as a signal of mislabeled idempotency.

**Rubric:** 3 = full stack including the detection signal; 2 = "add an idempotency key"; 1 = "be careful."

---

**Q4.** *(retries/idempotency · senior · medium)* "Implement `safe_retry(operation, *, idempotent, attempts, backoff)`. What are the edge cases?"

**Strong sketch:**

```python
def safe_retry(operation, *, idempotent, attempts=3, backoff=lambda i: min(2**i, 30)):
    if not idempotent:
        try:
            return RetryOutcome(ok=True, result=operation())
        except Exception as err:
            return RetryOutcome(ok=False, error=f"not retryable: {err}")
    for attempt in range(1, attempts + 1):
        try:
            return RetryOutcome(ok=True, result=operation())
        except TRANSIENT as err:
            if attempt == attempts:
                return RetryOutcome(ok=False, error=str(err))
            sleep(backoff(attempt))
```

Edge cases: classify retryable vs. permanent; jitter to avoid synchronized storms; max total wall-time, not just attempts; timeout per attempt (process-level); poisoned operations that succeed *and* throw (at-most-once vs at-least-once honesty).

**Rubric:** 3 = classification + jitter + honest semantics; 2 = loop with sleep; 1 = try/except.

---

**Q5.** *(planning/orchestration · mid · medium)* "What's the difference between a plan and a checklist a model writes for itself?"

<details>
<summary>Expected answer</summary>

A plan is *harness-owned data*: machine-checkable (dependencies, tools, permissions), enforced by the executor, survivable across sessions (checkpoints), and auditable. A model's self-checklist lives in context — invisible to the harness, unverifiable, and lost on compaction or session end.
</details>

**Rubric:** 3 = ownership + enforcement + persistence; 2 = "plans are structured"; 1 = no real distinction.

---

**Q6.** *(planning/orchestration · junior · easy)* "Why is 'email the report' ordered last in every correct design?"

<details>
<summary>Expected answer</summary>

Because it is non-idempotent and irreversible: anything that can fail (fetches, builds, verification) must be allowed to fail *before* the action that cannot be un-sent. Ordering by reversibility — most reversible first, least reversible last, approval-gated — is the general rule.
</details>

**Rubric:** 3 = reversibility principle; 2 = "email depends on the report"; 1 = "it's convention."

---

**Q7.** *(production debugging · senior · hard)* "Your orchestrated pipeline intermittently takes 10× longer. Traces show retries. Diagnose and fix systematically."

**Expected answer:** Quantify: which steps, which errors, retry counts, backoff totals. If transient error rate rose (upstream degradation, rate limits), fix politeness (jitter, per-endpoint budgets, circuit breaker); if misclassified permanents are being retried, fix the error taxonomy; if timeouts too long, tighten per-attempt deadlines. Latency regression = (attempts − 1) × (backoff + attempt duration) — measure each term. Add circuit breaking so cascading upstream failure fails fast instead of multiplying.

**Rubric:** 3 = decomposition of latency + taxonomy check + circuit breaker; 2 = "add jitter"; 1 = "increase timeouts."
**Follow-up:** "How do you distinguish 'retry storm we cause' from 'upstream slow'?" (Retry counts per step vs. attempt durations; correlation with error class.)

---

**Q8.** *(planning/orchestration · senior · medium)* [DERIVED FROM PUBLIC JOB REQUIREMENTS] "Compare your orchestration layer to Temporal. What would you adopt from it and what do you keep custom?"

**Expected answer:** Adopt: durable execution (workflow state survives process death), idempotency-key conventions, failure-routing policies, visibility into histories. Keep custom (for agents): model-in-the-loop planning, context/compaction coupling, permission gates per step, agent-specific observability (token/cost accounting). The honest comparison: Temporal solves durability; agents add stochastic planners and untrusted-content concerns on top.

**Rubric:** 3 = specific adopt/keep split tied to agent-specific needs; 2 = generic praise of durability; 1 = "just use Temporal."
