# Lab 18 — Workflow as a state machine

**Module:** [07 — Planning and orchestration](../../chapters/module-07/README.md) · **Level:** 3 · **Effort:** ~3 h

## Learning objective

Turn orchestration from ad-hoc flags into an explicit state machine: a named
set of states, a transition table that makes illegal states unrepresentable,
events recording every move, checkpoints that persist position, and a crash
whose resume provably reaches the same end state as an un-crashed run. The
two properties Module 07 §4.6 promises — *no reachable illegal combination*
and *crash-resume equivalence* — are the graded outcomes.

**Prerequisites:** Module 05 (checkpoints), Module 07 (§4.3 retries, §4.6
state machines), Lab 05 (persistent state).

## Problem statement

A workflow engine with booleans (`is_running`, `did_succeed`, `retrying`)
cannot answer "where is this run?" after a crash — and it permits nonsense
(running *and* succeeded) that only shows up as a heisenbug. You will build
the <30-line discipline version and prove both properties mechanically.

## Architecture diagram

```mermaid
stateDiagram-v2
    [*] --> pending
    pending --> running: dependencies satisfied
    running --> succeeded: step criteria met
    running --> failed: retries exhausted / hard error
    running --> cancelled: human or deadline
    failed --> retry_pending: retry policy says yes
    retry_pending --> running: backoff elapsed
    pending --> blocked: upstream failed
    blocked --> pending: upstream recovered
```

## Starter code

Work in `solution/workflow.py`. The starter defines the state set, an empty
transition table you must fill, and the event log type. `harness.events` and
`harness.state_checkpoints` are available and are the intended substrate for
the event log and checkpoint (use them; do not hand-roll equivalents).

## Learner tasks

1. Fill `TRANSITIONS: dict[tuple[str, str], str]` — the legal `(state,
   event) -> state` pairs exactly as the diagram above.
2. `Workflow.transition(event)` — validate against the table; apply;
   append an event; **raise on illegal transitions** (the loud failure is
   the feature).
3. `checkpoint()` / `resume(checkpoint)` — persist `(state, step, attempt)`
   via the harness checkpoint store; resume restores position and *replays*
   events after it to rebuild in-memory facts.
4. Crash drill: run steps 1-2, checkpoint, simulate the crash (drop the
   object), resume, finish. Compare the full event stream to a never-crashed
   run — they must match.
5. Break step (see below) — make one transition illegal on purpose and
   watch the loud failure.

## Expected behavior

- `transition("succeed")` from `pending` raises `IllegalTransition` with
  the pair named.
- After crash + resume, the final event stream equals the un-crashed run's
  stream *exactly* (this is the graded equivalence).
- No sequence of legal transitions ever yields a step that is both running
  and succeeded — assert it by exhaustive walk of the table.

## Break step (mandatory)

Remove `("failed", "retry") -> retry_pending` from the table (one line).
Now a failed step can never re-enter the retry path: the run records the
failure loudly and gets stuck — *stuck is correct* here, because the policy
that would have retried is gone. Then check the stuck-state detector: a
`no_transition_for(N_steps)` alarm is the Module 10 hook. Restore the
transition and confirm retries flow again.

## Independent verification

`pytest labs/lab-18-workflow-state-machine/test_solution.py` — six checks:
the illegal-transition raise, exhaustive illegal-combination walk, checkpoint
round-trip, crash-resume equivalence (stream diff), stuck-after-removal, and
retry-restored.

## Reference solution

`solution/workflow.py` — builds on `harness.state_checkpoints`; the
transition table is data, so tests walk it without executing anything.

## Production limitations

- Single-step-granularity state; production workflows add per-step state and
  parallel branches (a state *vector*, not one enum) — the discipline is
  identical, the bookkeeping grows.
- The lab's crash is simulated (object drop + resume from checkpoint), not
  a real `kill -9`; a real crash additionally tests checkpoint durability
  (fsync semantics), which `harness.state_checkpoints` does address but this
  lab does not measure.
- No timeouts on states themselves — stuck-state *detection* is wired as a
  hook; enforcing it is Module 02's run-deadline machinery.
