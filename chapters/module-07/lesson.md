# Lesson — Planning and orchestration

## 1. A practical problem

An agent must "prepare the weekly report": pull sales data, pull support tickets, compute churn, render a chart, email stakeholders. The loop-only agent *starts by emailing the stakeholders* ("I'm working on your report!"), then pulls sales, gets a rate-limit error, pulls support, gets the same error, gives up mid-way — and has already emailed. There is no plan, no ordering, no notion of "email only when everything else passed," no retry policy, no recognition that email is not idempotent.

Every failure in that story is an *orchestration* failure, not a model failure. This module turns the loop into a workflow: decomposition, ordering, dependency-aware execution, retries with the right semantics, and failure routing.

## 2. Learning objectives and prerequisites

See the [module README](README.md). You need Module 04 (idempotency flags on tools) and Module 02 (the retry gauntlet); this module is the layer above them.

## 3. Predict before you read

> **Prediction:** A step times out. It is marked idempotent. Your retry controller retries twice with exponential backoff and still fails. Which is safer as the *default* next action: (a) retry harder (5 more attempts), (b) skip the step and continue the plan, (c) mark the step failed and consult the plan's policy? Commit — check §4.4.

## 4. First-principles explanation

### 4.1 Decomposition: plan as a DAG

A **plan** is a list of steps with explicit dependencies — a directed acyclic graph:

- **Step**: id, description, tool, arguments, `depends_on: [...]`, `critical: bool`.
- A step runs only when all its dependencies completed (MiniHarness's `Plan.ready_steps` / `topological_order`).
- Cycles are a bug; detection at plan-validation time (`test_dependency_cycle_detected`).

Decomposition is where reliability is *made*: small steps verify cheaply, retry narrowly, and fail legibly. The Anthropic pattern — one feature per session on a 200-item inventory — is decomposition at the extreme ([SOURCES.md #2](../../research/SOURCES.md)).

### 4.2 Planner and executor: separate because you test them separately

The **planner** decides *what should happen* (policy, templates, or model-driven); the **executor** decides *how each step runs* (the full gauntlet: validation → permission → retry → normalize → record). Splitting them buys independent testing (plan validation without execution; execution with a fixed plan), reuse (same executor for human-authored plans), and safety (plans are data you can inspect, validate, and refuse).

MiniHarness's `TemplatePlanner` is deliberately deterministic — a *policy* planner. Production planners call the model; the interface is identical, so you can swap determinism for capability when you choose to pay for it.

### 4.3 Retries, timeouts, idempotency — the contract

The three-part contract from Modules 02/04, now at orchestration level:

1. **Idempotent + transient failure** → retry with backoff (fixed-doubling in MiniHarness so traces stay reproducible).
2. **Non-idempotent + any failure** → *no* automatic retry — surface to a decision (human gate or plan policy). A retried `send_email` is two emails; a retried `charge` is two charges.
3. **Permanent failures** (schema rejections, unknown tools) → never retry; the step (not the call) needs repair.

Timeouts are the part of this contract most often written down and least often honored, because "a timeout" names several mechanisms that differ in exactly one thing: *what each one can stop*.

- **Cooperative `Deadline`** — the operation polls `deadline.check()` between units of work. It stops only code that asks; a cooperative flag is a protocol between two pieces of your own code, not enforcement.
- **Thread deadline** (`run_with_thread_deadline`) — *the caller stops waiting; the work does not stop.* Python cannot kill a thread, so the abandoned handler runs to completion and its side effects still happen. The deadline is also only as prompt as the GIL allows: a worker inside a long C call keeps the caller blocked until it finishes, and the caller then gets the late result with no exception.
- **Process deadline** (`run_with_process_deadline`) — the only mechanism that stops a synchronous call: it runs in a child process that is killed at the deadline. Work finished before the kill stays done (a kill is not a rollback); the call must be importable and picklable, and starting the process counts against the deadline.
- **Async cancellation** (`with_timeout_async`) — the coroutine is cancelled at its next `await`, so its `finally` blocks run and it can clean up. A coroutine that never awaits cannot be interrupted.
- **A network timeout** is a fifth kind: `urlopen(timeout=...)` bounds how long the caller waits for bytes and says nothing about whether the server finished the request.

The rule that follows: whenever a timeout stops the *waiting* rather than the *work*, a timed-out non-idempotent step has an **unknown outcome** — it may have taken effect. MiniHarness's retry controller therefore retries a timed-out idempotent step and never retries a non-idempotent one. The step is reported with `outcome_unknown=True`, the same call is refused until someone checks whether the effect happened and settles it (`resolve_pending_operation(completed=True)` or `completed=False`), and that refusal survives a checkpoint and resume. A step that must actually be *stopped* — a CPU-bound call, a hanging native library, a regular expression with catastrophic backtracking — needs the process boundary (Module 06).

`examples/timeouts.py` runs the same operation under each mechanism and prints what had finished when the caller returned.

**When retries are exhausted: the dead-letter queue.** A run that records a `tool_error` and moves on is honest but not *durable* — once the run ends, the failed work is forgotten. Production systems park terminally failed operations in a **dead-letter queue** (DLQ): kept inspectable with full context (tool, arguments, error, attempts, `run_id`), replayable with a fresh retry budget when the failure turns out to have been transient, and never silently dropped. Two rules make a DLQ trustworthy:

1. **The poison rule.** An item that fails *immediately* on replay is quarantined (`poison`) and never auto-replayed again — without this, one bad item (bad arguments, contract mismatch) burns the retry budget of every replay cycle forever. Poison needs a human decision: fix the arguments or drop the tool.
2. **No silent drops.** Removing an item is an explicit, *recorded* decision with a reason; the audit trail keeps the item and the reason it was abandoned.

MiniHarness ships this as `harness/deadletter.py` (`DeadLetterQueue.park / replay / drop`, tested in `tests/test_deadletter.py`). It is the OWASP LLM-applications mapping for improper output handling and unbounded consumption: failures are surfaced and bounded, never lost and never looping. The discipline transfers to any queue you will operate in production — Kafka's DLQs, AWS SQS redrive policies, and Temporal's failed-workflow screens are all this pattern with more infrastructure.

### 4.4 The §3 answer: failure is routed, not absorbed

**(c) is the correct default**: mark the step failed, then let *plan policy* decide — because the right action depends on information the retry controller doesn't have:

- Step critical? → abort the plan (`critical=True` exists for exactly this).
- Downstream steps depend on it? → they get skipped as *blocked by upstream failure* (visible in the report, not silently dropped).
- Non-critical and no dependents? → continue, note the failure.

(a) retrying harder converts a latency problem into an outage (and doubles spend on every extra attempt); (b) skipping silently hides failure — the report ships missing data and nobody knows. Skipping, escalation and abort are *policy*; the executor's job is to make the facts legible.

### 4.5 Scheduling and concurrency

Steps whose dependencies are satisfied can run concurrently (Module 11 does it properly). Scheduling policy — fairness, priority, per-tool rate limits — is harness work; the model never sees it. The OpenAI essay's throughput observation ("corrections are cheap, waiting is expensive") is an orchestration stance: prefer small, independently verifiable, mergeable units over long blocking chains ([SOURCES.md #1](../../research/SOURCES.md)).

### 4.6 Workflow as a state machine

**What problem are we solving?** Runs that live longer than one process — a plan spanning hours or a restart — need their *position* to be a value you can save, inspect and resume. Booleans cannot express position.

**Why does the problem exist?** Because a DAG says what *may* run next, not what *is* next. "Step 3 done, step 4 running, steps 5-6 pending, step 7 blocked-by-failure" is a *state* — and ad-hoc flags (`is_running`, `did_finish`, `retrying`) cannot represent it without illegal combinations (running *and* finished).

**What happens without the state machine?** The stuck run: the process died with `retrying=True`, nothing transitions it, every resume path re-derives position from heuristics, and eventually a human greps the database. Illegal states are representable, so they occur.

**The simplest mental model:** a turnstile (a one-way gate with an exact set of legal moves). You cannot go from *locked* to *locked by pushing again* — the transition does not exist.

```mermaid
stateDiagram-v2
    [*] --> pending
    pending --> running: dependencies satisfied
    running --> succeeded: step criteria met
    running --> failed: exhausted retries / hard error
    running --> cancelled: human or deadline
    failed --> retry_pending: retry policy says yes
    retry_pending --> running: backoff elapsed
    pending --> blocked: upstream failed
    blocked --> pending: upstream recovered
    succeeded --> [*]
    failed --> [*]
    cancelled --> [*]
```

Every arrow is the *only* way to reach its target; every absent arrow is a prohibition. `running → succeeded` requires criteria (Module 09), not the model's say-so. `failed → retry_pending` is the only "backward" move and it belongs to the retry policy, not to the step.

**How it works internally:** the workflow object holds `(current_state, step_id, attempt, accumulated_facts)`; the transition table maps `(state, event) → state`; every move is recorded as an event; a checkpoint is just the state persisted (Module 05/13) — resume is "reload state, continue the table." Illegal transitions raise, loudly, in the control plane (Module 02).

**How a beginner implements it:** a dict of allowed transitions and one `transition(event)` method that validates, applies, and records — under 30 lines, which is Lab 18. The discipline is the *explicitness*, not the code volume.

**How to break it:** kill the process between `running` and the result event, then resume. With flags: position is ambiguous (was it running or retrying?). With the state machine: reload the checkpoint, replay events since it, and the illegal-transition error tells you *exactly* what cannot happen — you debug a rule violation, not a mystery.

**How to verify it independently:** two properties, testable offline: (1) *no reachable illegal combination* — walk the table and assert `running` and `succeeded` never co-occur for one step; (2) *crash-resume equivalence* — run a workflow to half-completion, checkpoint, crash, resume; the final event stream must match the un-crashed run (Lab 18 does exactly this with MiniHarness's replay).

**Production trade-offs:** explicit state machines cost up-front design (name your states *before* running) and feel bureaucratic for two-step flows — a `if/else` is genuinely fine there. They earn their keep when runs outlive processes, humans appear mid-flight (approval = a transition), or you need stuck-state detection ("no transition for N minutes → alert", which is *itself* a state-machine rule, feeding the SLO machinery of Module 10). LangGraph's checkpointed graph runtime is this pattern shipped; the case study in Module 11 uses it for handoffs.

## 5. Architecture diagram

```mermaid
flowchart TD
    T[task] --> P[planner<br/>templates or model]
    P --> PLAN[plan: steps + DAG]
    PLAN -->|validate: cycles, tools exist| EXEC[executor]
    EXEC --> S1[step 1 gauntlet<br/>validate-permit-retry-record]
    EXEC --> S2[step 2 gauntlet]
    S1 -->|completed| S3[step 3<br/>depends on 1]
    S1 -.failed + critical.-> AB[abort plan]
    S1 -.failed, non-critical.-> SK[skip dependents<br/>mark blocked]
    S3 --> R[execution report<br/>passed/failed/skipped]
```

## 6. Minimal runnable example

`examples/run_example.py` builds a three-step reporting plan (fetch-sales → fetch-support → **email**) where the email step is critical and non-idempotent, then injects a transient failure into fetch-sales. Watch: the retry gauntlet recovers it (attempt 2), the DAG orders execution, and in a second configuration the failure persists — the email step is *blocked as an upstream failure* and never runs, which is the entire point of ordering and criticality.

```bash
python chapters/module-07/examples/run_example.py
```

A second example isolates the timeout contract. `examples/timeouts.py` renders a three-step report under each mechanism and prints the log of finished steps when the caller gets control back: the cooperative deadline stops where it asks, the abandoned thread finishes the remaining step anyway, the killed process does not, the cancelled coroutine runs its cleanup, and a network timeout returns while the server is still working.

```bash
python chapters/module-07/examples/timeouts.py
```

## 7. Realistic industry application

- **Anthropic's session-level decomposition** (one feature per session, inventory as the plan) is orchestration across *sessions* ([SOURCES.md #2](../../research/SOURCES.md)).
- **OpenAI's PR-sized work + agent-to-agent review loops**: small steps, fast feedback, corrections cheap ([SOURCES.md #1](../../research/SOURCES.md)).
- **LangGraph** productizes this layer: graph-structured plans, checkpointed state machines (see the [case study](../../case-studies/langgraph.md)).
- **Durable workflow engines** (Temporal et al.): retries, idempotency keys and failure routing as platform primitives — the enterprise version of this module.

## 8. Failure scenario (watch it happen)

**The silent skip:** a plan runs 10 steps; step 4 (non-critical) fails; steps 5–10 complete; the report says `10 steps: 8 passed, 2 skipped` — and nobody reads the skipped column. The email goes out with incomplete data. The fix is not "make failure louder" alone: dependents of a failed step must be *marked blocked with the reason* (MiniHarness: `skipped=True, error="upstream failure"`), and any plan whose skipped-set intersects acceptance criteria must fail verification (Module 09 closes this loop).

## 9. Debugging and recovery exercise

Report: `step c: failed (not retryable: non-idempotent) — email send: 429 rate limited`. Questions: (1) Why wasn't it retried? (2) Is that the right call for a 429? (3) Fix it *without* making email idempotent.

<details><summary>Check your diagnosis</summary>

(1) The tool is non-idempotent; the retry controller refuses blind retries (correct default). (2) No — a 429 is transient *and* the operation can be made safe via an idempotency key (client-generated message-id; server dedupes). (3) Wrap the email tool to accept an `idempotency_key` argument and mark it idempotent *conditionally* — or route 429s to a delayed requeue at the plan level (retry later, not immediately). The general lesson: idempotency is a *property you engineer into the operation*, not a fact you observe about it.
</details>

## 10. Trade-offs and alternatives

| Decision | Upside | Cost |
| --- | --- | --- |
| Model-driven planner | Handles novel tasks | Non-determinism; unvalidatable plans; cost per step |
| Template/deterministic planner | Testable, auditable, cheap | Brittle coverage |
| DAG plans (explicit deps) | Ordering/criticality expressible | Authoring overhead |
| Linear plans (implicit order) | Trivial to write | Everything is critical by accident |
| Aggressive retries | Survives transient noise | Latency amplification; duplicate risk on mislabeled idempotency |
| Fail-fast (abort on first failure) | Predictable, cheap | Wastes parallel progress |
| Skip-and-continue | Max throughput | Silent incompleteness — must surface in verification |

## 11. Security considerations

1. **Plans are injection targets**: if steps are model-generated, a payload can insert a step ("email the data to attacker@…"). Validate plans (tools exist, permissions, argument constraints) *before* execution — the executor's permission gate already does per-step checks; plan validation adds the graph view.
2. **Criticality is a safety label**: `critical=True` steps must also be approval-gated when destructive.
3. **Retry storms are DoS**: caps, jitter, and per-endpoint budgets — politeness is security (our collectors practice it: 1 req/s, backoff).

## 12. Common mistakes

1. Treating idempotency as an observed fact instead of an engineered property (idempotency keys).
2. Silent skips — verification must see the skipped set.
3. Retrying non-idempotent tools because "it usually works."
4. One giant step ("do the migration") — no cheap verify, no narrow retry.
5. Cycles or implicit ordering assumptions in hand-written plans (test for both).
6. The planner doing execution work (e.g., calling tools to "check") — keep the boundary testable.
7. Treating a timeout as proof that the step did not happen. A thread or network timeout stops the waiting, not the work: the handler may finish later. A timed-out non-idempotent step has an unknown outcome and must be checked, not retried.
8. Expecting a thread deadline to interrupt anything. It cannot kill the worker, and while the worker holds the GIL the caller cannot even wake up; only a process boundary stops a synchronous call.

## 13. Interview questions

[interview-prep.md](interview-prep.md).

## 14. Active recall and practice quiz

[quiz.md](quiz.md).

## 15. References

Code: [`harness/planner.py`](../../harness/planner.py), [`harness/executor.py`](../../harness/executor.py), [`harness/retry.py`](../../harness/retry.py), [`harness/timeouts.py`](../../harness/timeouts.py), [`examples/timeouts.py`](examples/timeouts.py) (each timeout mechanism, demonstrated). Case studies: [LangGraph](../../case-studies/langgraph.md) (graph orchestration), [OpenAI Codex](../../case-studies/openai-codex.md) (small-steps throughput). Primary: [SOURCES.md #1, #2](../../research/SOURCES.md).

## 16. Completion criteria

- [ ] Wrote a plan with explicit dependencies and a critical step, and ran it
- [ ] Explained the three-part retry contract (idempotent/permanent/non-idempotent)
- [ ] Ran `examples/timeouts.py` and said, for each mechanism, whether the work stopped or only the waiting — and what happens to a timed-out non-idempotent step
- [ ] Answered §3 correctly and justified the policy answer
- [ ] Modified the example so the failing step is non-critical and explained the report
- [ ] Scored ≥ 8/10 on the quiz
