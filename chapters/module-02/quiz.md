# Module 02 quiz — active recall

**Q1.** Name the stages of one agent turn, in order, including the two guard checkpoints.

<details><summary>Answer</summary>

Assemble context (budget check) → model call → [tool calls: permission check → execute with retry → observation] → record events → turn-budget check → repeat; final answer → verification (if criteria) → terminal state. Guards: permission gate before each tool; budget check before each new turn.
</details>

**Q2.** List the four budgets a loop needs and the runaway each prevents.

<details><summary>Answer</summary>

Turn budget (infinite loops), token budget (context explosions), tool budget (ping-pong retries), time budget (slow-forever runs).
</details>

**Q3.** A run ends with status `failed` and error `turn budget exhausted after 6 turns`. Is this a bug or a finding? What do you do with it?

<details><summary>Answer</summary>

A finding: the task did not fit the configured shape. Route to better decomposition (Module 07), larger context or budget, or human escalation — after reading the trace to see *why* turns were spent.
</details>

**Q4.** Rank: hard kill vs. cooperative cancellation vs. running out of context — for safely stopping a runaway agent. Why?

<details><summary>Answer</summary>

Cooperative cancellation (check flag between steps, finish current tool, persist state) > hard kill (loses unpersisted work; sometimes necessary) > context exhaustion (never acceptable — the run dies of memory failure with no way to summarize or recover).
</details>

**Q5.** What does it mean that "termination is a policy, not an accident"? Give the four terminal states.

<details><summary>Answer</summary>

The harness decides when and how a run ends, with explicit states: completed (final answer), verified/failed_verification (criteria checked against artifacts), failed (budgets/errors), interrupted (external pause). "The model stopped" is one trigger, not a design.
</details>

**Q6.** The trace shows ten identical `tool_call` events with `TOOL ERROR: not found` observations. Name the pathology and two loop-level fixes.

<details><summary>Answer</summary>

Ping-pong loop (no adaptation, no memory of failure). Fixes: per-argument-set call cap with escalation; make the observation actionable ("not found — call list_files first"); a scratchpad note recording the failed attempt (context-level).
</details>

**Q7.** Why does MiniHarness stay synchronous when production agents are async?

<details><summary>Answer</summary>

Determinism and testability: sync loops with a scripted mock produce byte-identical traces. Async buys concurrency (Module 11) at the cost of scheduling nondeterminism — a trade made deliberately for teaching, mirroring the "understand the boring version first" principle.
</details>

**Q8.** What must happen when a permission check denies a tool call, for the denial to mean anything?

<details><summary>Answer</summary>

The observation must change the model's subsequent behavior — either the text directs it to an allowed alternative, or repeated denials escalate (human gate, task failure). A denial the loop ignores is a speed bump, not a boundary.
</details>

**Q9.** Why is "the model produced a string that looked like JSON" a loop bug, and where is it fixed?

<details><summary>Answer</summary>

Machine-consumed model output must be parsed and schema-validated at the boundary *before* execution; ad-hoc string parsing makes failures non-deterministic. Fixed by typed tool schemas and validation (Module 04 / `harness/tools.py`).
</details>

**Q10.** What property of the event log makes harness behavior testable, and what test enforces it in this repo?

<details><summary>Answer</summary>

Byte-identical logs for identical runs (determinism); enforced by `tests/test_determinism.py` (`assert_identical` via semantic log diff).
</details>

**Q11.** Which statement describes the control plane in an agent harness, and what breaks when tool bodies make control-plane decisions?

<details><summary>Answer</summary>

The control plane is everything that *decides*: the loop, permission policy, state, budgets, verification. When a tool body embeds its own retry policy (a decision), policy silently travels with the tool — the same call site behaves differently in another harness, and decisions become untestable and unrecoverable in isolation. The rule: execution-plane code reports observations as data and never changes its own permissions.
</details>

**Q12.** A crash kills the process mid-task. Why does the control-plane/execution-plane split make recovery tractable?

<details><summary>Answer</summary>

Decisions and state live in the control plane and are checkpointed; the execution plane is stateless-and-rebuildable (tools, sandbox, workspace). After a crash you reconstruct execution, resume from the last checkpoint, and re-verify against original criteria — completed side effects are guarded by idempotency records, not luck.
</details>

**Q13.** Where does middleware run relative to the permission gate, and what can it never do?

<details><summary>Answer</summary>

It wraps execution only: pre hooks fire AFTER validation and the permission policy have approved the call, and post hooks transform the rendered result. It can add restrictions (deny with a reason) but never lift them — a middleware never runs for a call the policy denied, so it cannot re-enable a denied tool. The gate stays inside the gauntlet where nothing user-supplied can bypass it.
</details>

**Q14.** Why is the middleware chain an ordered list rather than a soup of hooks, and what do pre/post orders look like?

<details><summary>Answer</summary>

Determinism: fixed order means identical runs produce byte-identical traces — a soup (dict/set of hooks) would make trace order depend on iteration order. Pre runs in registration order; post runs in REVERSE order (the onion unwinding — first-in is last-out). Reference middlewares: RateLimiter (OWASP LLM10 at call level) and RedactingMiddleware (OWASP LLM02 second site).
</details>
