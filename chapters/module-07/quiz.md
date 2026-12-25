# Module 07 quiz — active recall

**Q1.** What fields does a plan step carry, and what does `depends_on` give you that step order in a list does not?

<details><summary>Answer</summary>

step_id, description, tool, arguments, depends_on, critical. Explicit dependencies make ordering machine-checkable, enable parallel execution of independent steps, and let failure propagate to exactly the affected dependents (blocked-with-reason, not silent skip).
</details>

**Q2.** Why split planner from executor? Give the testing argument.

<details><summary>Answer</summary>

Independent testing (validate plans without executing; execute fixed plans), reuse (same executor for human- and model-authored plans), and safety (plans are inspectable data you can refuse before running).
</details>

**Q3.** State the three-part retry contract.

<details><summary>Answer</summary>

Idempotent + transient → retry with backoff. Non-idempotent + failure → no automatic retry, surface to policy/human. Permanent (schema/unknown tool) → never retry; repair the step.
</details>

**Q4.** A step fails. What are the three policy routes, and who decides between them?

<details><summary>Answer</summary>

Abort (critical step), skip dependents (non-critical, marked blocked with reason), continue (no dependents). Plan policy decides — the executor supplies the facts; retrying harder or silently skipping are both wrong defaults.
</details>

**Q5.** Why is "make the email tool idempotent" not the fix for 429-on-email — and what is?

<details><summary>Answer</summary>

Idempotency is engineered, not wished: give the operation an idempotency key (client-generated message-id, server dedupes) so retries are safe; or requeue 429s with delay at the plan level. Blind retry of a non-idempotent send duplicates side effects.
</details>

**Q6.** What is the "silent skip" failure, and which other subsystem closes it?

<details><summary>Answer</summary>

Non-critical steps fail, dependents are skipped without visibility, the report ships incomplete. Closed by marking skips blocked-with-reason AND by verification: acceptance criteria that intersect the skipped set must fail the task (Module 09).
</details>

**Q7.** Deterministic template planner vs. model planner — when do you pay for the model?

<details><summary>Answer</summary>

Templates for known task shapes (testable, auditable, free); pay for model-driven planning on novel tasks — accepting non-determinism, cost per step, and the need to validate generated plans before execution.
</details>

**Q8.** Name the timeout mechanisms in MiniHarness and, for each, what it can actually stop. What is known about a step whose call timed out?

<details><summary>Answer</summary>

Cooperative `Deadline`: stops only code that polls it. Thread deadline: stops the *waiting* — the abandoned worker keeps running and its effects still happen (and the caller cannot even wake up while the worker holds the GIL). Process deadline: stops the *work* by killing the child process; work finished before the kill stays done. Async cancellation: stops the coroutine at its next `await`, so cleanup runs. A network timeout bounds the wait for bytes, not the server's work.

A timed-out call therefore tells you the caller stopped waiting, not that the step did not happen: for a non-idempotent step the outcome is *unknown* — it is not retried, and the same call is refused until someone checks and settles it.
</details>

**Q9.** Why are retry storms a security issue?

<details><summary>Answer</summary>

Unbounded retries are a self-inflicted DoS (amplified latency, spend) and look like an attack to upstreams (more rate limiting). Caps, jitter and per-endpoint budgets — politeness is security.
</details>

**Q10.** What can a prompt-injected plan do, and which two defenses stop it?

<details><summary>Answer</summary>

Insert malicious steps (exfiltration email) or reorder critical steps. Defenses: plan validation before execution (tools exist, permissions, argument constraints) plus the per-step permission gate.
</details>

**Q16.** Why is a DAG insufficient for resuming a long-running plan, and what does the state machine add?

<details><summary>Answer</summary>

A DAG expresses what MAY run next, not what IS next — position is not a value in the graph. The state machine makes position a first-class value (state, step, attempt, facts) with a transition table: saveable (checkpoint), resumable (reload + continue), and illegal-combination-free by construction (running+finished cannot coexist because no transition produces it).
</details>

**Q17.** A workflow step is found in state `running` but the process died an hour ago. What does the state machine tell you, and what would flags have told you?

<details><summary>Answer</summary>

State machine: checkpoint + event replay reveal the last legal transition and which event never arrived — you can drive it to failed/cancelled deterministically or resume from the checkpoint. Flags: ambiguous (retrying? hung? done-not-recorded?) — someone greps and guesses; the stuck state is undetectable in-band.
</details>

**Q18.** Which two offline-verifiable properties make a workflow state machine trustworthy, and how does Lab 18 test them?

<details><summary>Answer</summary>

(1) No reachable illegal state combination — walk the transition table and assert exclusivity invariants; (2) crash-resume equivalence — run to midpoint, checkpoint, crash, resume, and diff the final event stream against the un-crashed run (MiniHarness replay does the diff).
</details>

**Q19.** What is the poison rule in a dead-letter queue, and what failure does it prevent?

<details><summary>Answer</summary>

An item that fails immediately on replay is quarantined (poison) and never auto-replayed again. Without it, one bad item (bad arguments, contract mismatch) burns the retry budget of every replay cycle forever — the queue becomes an infinite loop with a human watching. Poison requires a human decision: fix or drop.
</details>

**Q20.** Why must a dead-letter drop be explicit and recorded?

<details><summary>Answer</summary>

A silent deletion from the failure queue is indistinguishable from the failure never having happened — the audit trail loses both the item and the fact that someone decided to abandon it. Drops carry a reason; the item stays in the report with status=dropped. "Never silently dropped" is the DLQ's whole contract with the operator.
</details>
