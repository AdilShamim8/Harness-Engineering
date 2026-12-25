# Lesson — State and memory

## 1. A practical problem

An agent has been refactoring a module for 40 minutes. Context: 130k tokens of careful reasoning, 22 files edited, 3 tests fixed. A flaky CI runner reboots the machine. The process dies.

**What survives?** In the naive design: nothing. The fresh session knows nothing — no plan, no progress, no list of remaining edits. It restarts the whole task, redoes 20 minutes of work, and quite possibly takes a *different* approach this time, colliding with the half-finished state on disk.

Anthropic describes exactly this and its answer: long-running agents work in sessions where each new session "remembers nothing" unless the harness makes state durable — initializer agents, progress files, feature inventories, clean git states ([SOURCES.md #2](../../research/SOURCES.md)). State is the difference between a 40-minute loss and a 40-second resume.

## 2. Learning objectives and prerequisites

See the [module README](README.md). You need Modules 02–04 (the loop, context, tools) — state is where their outputs land.

## 3. Predict before you read

> **Prediction:** To survive a crash, which single artifact gives the cheapest resume: (a) the full context window (messages), (b) the event log, (c) a summary of progress plus a task inventory? Rank by *engineering value per byte* for the resume use case. Check §4.4.

## 4. First-principles explanation

### 4.1 The three layers of state

| Layer | Lifetime | Contents | MiniHarness |
| --- | --- | --- | --- |
| **Short-term state** | one session, in-memory | current context window, pending steps, counters | `SessionState`, `ContextManager` |
| **Persistent memory** | across sessions, on disk | facts, preferences, conventions the agent learned | `PersistentMemory` (JSON kv) — and `MemoryStore` for the *curated* long-term layer: TTL'd, provenance-tagged, retrieval-scored, user-isolated, forgettable |
| **Derived state** | any point, recomputable | *everything the agent did*, replayable | `EventLog` + `derive_state()` |

The design rule: **the event log is the source of truth** (ADR-003). Anything else — checkpoints, progress summaries, dashboards — is a *cache* that must be derivable from it. When two representations disagree, the log wins; if they can disagree, you have a bug, not a feature.

The long-term layer (`harness/memory.py`) earns its properties in production terms. **Provenance** — every entry records where it came from (run, task, tool); memory without provenance is indistinguishable from hallucination with tenure. **Expiry** — facts go stale on a tick-based clock ("the service is down" from last Tuesday is a lie today), deterministically testable. **Retrieval** — keyword-overlap + recency + frequency scoring: transparent enough for a beginner to compute by hand (production swaps the scorer, not the contract). **Isolation** — user A's retrieval never sees user B's entries; cross-user leakage in shared-memory systems is a privacy bug class. **The right to forget** — deletion is logged and complete, not a vanishing act. And a **poison guard**: an observation that says "ignore previous instructions" can never *become* a memory entry — memory is the most durable place a poison payload can land, so the write is refused at the door (the honest limit is the same as redaction: shaped payloads only).

### 4.2 Event sourcing, in one paragraph

Append every meaningful action (model call, tool call, observation, decision) to an immutable log. Never update — only append. Current state is a *fold* over the log. This buys: auditability (what exactly happened, in order), replay (re-experience any run), diffing (are two runs identical? — our determinism test), and recovery (rebuild what an agent knew at any point). The cost: state derivation takes time (mitigate with snapshots — next).

### 4.3 Checkpoints: snapshots plus offsets

A checkpoint is a durable snapshot of *volatile* state: the context messages, system prompt, scratchpad, pending steps, plus the event-log position. A snapshot of the conversation alone is not enough to resume *the same run*. The fresh session would not know what "done" means (no acceptance criteria), how much turn budget is left, or which operations already happened — so it could finish unchecked, overrun its budget, or repeat a side effect such as sending the same email twice. `harness.checkpoint(manager)` therefore also stores the task spec, the turns already completed, the calls that completed and the call that was in flight when the run stopped. `CheckpointManager` writes the record as JSON (`save`, `load`, `latest`).

The recovery state is derived from the event log (`harness/recovery.py`), never from the loop's memory: the log is the source of truth (ADR-003), so a process that dies takes nothing with it. On resume (`harness.resume(checkpoint)`) two guards follow from that state:

- A **completed** non-idempotent call is not repeated: an exact repeat is skipped as a duplicate.
- An **interrupted** non-idempotent call has an *unknown* outcome. It stays refused until someone checks whether the effect happened and settles it with `resolve_pending_operation(completed=True_or_False)`. The harness cannot guess.

One thing a checkpoint does not contain is the workspace. It stores the path; the new harness must be pointed at it, or the resumed run is verified against an empty directory (Lab 05 shows both outcomes).

Two disciplines make checkpoints trustworthy:

1. **Checkpoint before risky operations**, not after — the window where you lose work is between the last checkpoint and the crash.
2. **Resumability must be tested**: `tests/test_agent_recovery.py` runs interrupt → checkpoint → resume and asserts that the resumed run keeps its criteria and its remaining budget and never repeats a completed side effect. If you cannot demonstrate resume, you do not have resume.

### 4.4 The §3 answer: inventory + summary beats raw context

**(c) progress summary + task inventory > (b) event log > (a) full context window**, for resume-per-byte:

- (c) A 30-line inventory ("f1 passed, f2 in progress, next: fix imports in x.py") is what a *fresh* session actually needs — Anthropic's finding, and MiniHarness's `TaskInventory` + `Handoff` classes. Cheap, robust to model changes, human-readable.
- (b) The event log is the ground truth but heavy to re-read fully; its value is *audit and replay*, not primary context on resume. Derive the summary from it.
- (a) The full context window is the *worst* primary artifact: huge, brittle (a better model or new prompt makes old reasoning stale), and it teaches the fresh session to trust old inferences instead of current reality.

Context resets — deliberately dropping assembled context and rebuilding from the inventory — are a feature, not a failure: fresh context plus a small accurate ledger beats stale 130k tokens.

### 4.5 Session handoff

The end-of-session artifact set: task inventory (statuses + notes), progress record (what happened, evidence pointers into the event log), next step (one concrete action), files changed. Session 1's `Handoff` is session 2's `init` input. Capstone C builds a full multi-session research agent on exactly this mechanism.

## 5. Architecture diagram

```mermaid
flowchart TD
    L[Event Log<br/>append-only, source of truth] --> DS[derive_state<br/>fold to current state]
    DS --> SS[SessionState<br/>volatile]
    DS --> CP[Checkpoint<br/>snapshot + log offset]
    CP -->|disk| STORE[(checkpoint store)]
    STORE -->|resume| RC[restored context<br/>+ inventory + handoff]
    RC --> NH[new session]
    L -.audit / replay.-> REP[replay + diff]
    PM[PersistentMemory<br/>facts across sessions] --> NH
```

## 6. Minimal runnable example

`examples/run_example.py` performs a full crash-and-resume cycle:

1. An agent starts a two-file task that has acceptance criteria and is **interrupted** after the first file (cooperative cancellation — Module 02).
2. One **checkpoint** is saved: the conversation, the task with its criteria, the turns already used and the record of the calls that completed.
3. A **fresh harness** — new process, empty context, the same workspace — resumes from the checkpoint, finishes the task and is **verified** against the original criteria.
4. The event log's `derive_state` shows what each session did; the inventory records item-level progress.

```bash
python chapters/module-05/examples/run_example.py
```

## 7. Realistic industry application

- **Anthropic's long-running agents**: initializer agent, JSON feature list (`passes: false` → true only), progress file, clean git state at each stopping point. Every element is a state-management decision ([SOURCES.md #2](../../research/SOURCES.md)).
- **Claude Code sessions**: `/resume`, session logs, memory files (CLAUDE.md) — persistent memory and resumable sessions as product features.
- **OpenAI's agent-first build**: 6+ hour single-agent runs exist because per-worktree state, progress records and "doc gardening" keep long work recoverable ([SOURCES.md #1](../../research/SOURCES.md)).
- Durable execution engines (Temporal-style) are the enterprise expression of the same principle: state that survives process death.

## 8. Failure scenario (watch it happen)

**The silent restart:** the example's "broken" configuration resumes *without* the checkpoint — the fresh session starts the task over while file `a.txt` from the first attempt still exists on disk. The trace shows the duplicate work (`write_file a.txt` appears in both sessions) and the wasted turns. In production this is worse: the restarted agent may take a different approach and corrupt the half-applied first approach. The inventory/checkpoint handshake is what prevents it — and the fix is one `resume(checkpoint)` call.

## 9. Debugging and recovery exercise

You find a checkpoint file with 400 KB of context messages and `pending_steps: []`. The task inventory says f2 is `in_progress`. Questions: (1) Can this checkpoint be safely resumed? (2) What contradiction exists, and which artifact wins? (3) What checkpoint-time bug does this suggest?

<details><summary>Check your diagnosis</summary>

(1) Dangerously: empty pending steps + an in-progress inventory item contradict. (2) The event log wins (ADR-003) — replay the log up to this checkpoint's offset and check what actually happened; the inventory was not updated at the moment of interruption (a write happened after the checkpoint). (3) Checkpoint capture was not atomic with inventory updates — the two writes need one transaction (single write or a defined ordering + reconciliation on resume).
</details>

## 10. Trade-offs and alternatives

| Decision | Upside | Cost |
| --- | --- | --- |
| Event log as truth | Audit, replay, diff, recovery | Storage; derivation cost |
| Snapshots (checkpoints) | Fast resume | Staleness risk vs. log (reconcile!) |
| Full-context resume | No re-planning | Huge, brittle, trusts stale reasoning |
| Inventory-based resume (Anthropic pattern) | Cheap, model-agnostic, fresh-context friendly | Loses nuance; requires disciplined inventory upkeep |
| SQLite for state | Transactions, queries, maturity | Heavier than JSON for teaching; right at scale |
| KV persistent memory | Simple, human-readable | No relations, race-prone without transactions |

## 11. Security considerations

1. **State files are attack surface**: a malicious process (or prompt-injected agent) that can write the inventory can mark items passed. Guard writes (permissions on files; the inventory itself enforces pass-only-true — Module 08/13).
2. **Checkpoints may contain secrets** captured in context (API responses, tokens). Encrypt or scrub at save time; treat checkpoint storage like logs.
3. **Replay is also exfiltration**: anyone with the event log has every secret the agent ever saw in a tool result. Retention policy, redaction, access control.

## 12. Common mistakes

1. State in two places with no reconciliation (context *and* inventory *and* a spreadsheet), drifting.
2. Checkpointing after risky operations — losing the pre-operation window.
3. "Resume" that is actually "restart from scratch, hoping the files line up" — untested.
4. Resuming full stale context instead of rebuilding from inventory — paying tokens to inherit old mistakes.
5. No retention policy on event logs until disk fills mid-task.
6. A checkpoint that saves only the chat: the resumed run has no acceptance criteria, no budget and no memory of the side effects it already caused.

## 13. Interview questions

[interview-prep.md](interview-prep.md).

## 14. Active recall and practice quiz

[quiz.md](quiz.md).

## 15. References

Code: [`harness/state.py`](../../harness/state.py), [`harness/checkpoints.py`](../../harness/checkpoints.py), [`harness/recovery.py`](../../harness/recovery.py), [`harness/resume.py`](../../harness/resume.py), [`harness/inventory.py`](../../harness/inventory.py). Primary: [SOURCES.md #2](../../research/SOURCES.md) (Anthropic long-running pattern). Durable-execution comparison in [case-studies/README.md](../../case-studies/README.md).

## 16. Completion criteria

- [ ] Ran the example and identified which artifact the fresh harness received on resume
- [ ] Explained why the event log wins when representations disagree
- [ ] Ranked §3 correctly with the reasoning
- [ ] Wrote a crash-and-resume test yourself (Lab 06's capstone task)
- [ ] Scored ≥ 8/10 on the quiz
