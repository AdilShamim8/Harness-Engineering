# Lesson — Distributed and multi-agent systems

## 1. A practical problem

Three agents work in the same repo in parallel: one writes the migration, one updates the tests, one updates the docs. All three open the same file, each reads a version, each writes their own — the last writer wins, and the test updates silently vanish. No process crashed; nothing looks red. Four hours later, someone notices the docs describe an API the code no longer has.

Meanwhile, one agent needs a resource another holds, and holds one the first needs. Both "wait politely" — forever. A deadlock, wearing agent clothing.

Multi-agent systems inherit *all* the classic distributed-systems problems — lost updates, races, deadlocks, partial failure — plus new ones: agents negotiate in natural language, their "protocols" are soft, and their coordination behavior is stochastic. Anthropic's long-running-agent post explicitly flags the open question: does one general-purpose agent beat a multi-agent split? — honest answer: *it depends, and the evidence is thin* ([SOURCES.md #2](../../research/SOURCES.md)).

## 2. Learning objectives and prerequisites

See the [module README](README.md). You need Modules 05 (state), 07 (orchestration) — this module multiplies them.

## 3. Predict before you read

> **Prediction:** Two agents must both edit file `X` and then file `Y`. Agent 1 locks X, agent 2 locks Y, each waits for the other. Rank these fixes by long-term robustness: (a) always lock in alphabetical order; (b) add a lock timeout; (c) one coordinator assigns file ownership so no two agents touch the same file. Check §4.4.

## 4. First-principles explanation

### 4.1 The questions to ask of any multi-agent design

Same as any distributed system, adapted:

| Question | Agent-specific form |
| --- | --- |
| Who owns this state? | Which agent may write this file/record — and who enforces it? |
| What happens on partial failure? | Agent 2 of 3 dies mid-pipeline — what is rolled back, retried, orphaned? |
| How are concurrent writes serialized? | Do two agents edit the same file? Locks, ownership, or merge? |
| What are the invariants? | Docs match code; tests match API — who checks, atomically? |
| How do agents communicate? | Shared files, message queue, or natural-language handoff — each with failure modes |

If a design cannot answer these, it is a race condition with extra steps.

### 4.2 Ownership beats locking

For agents, **task ownership** (the coordinator assigns each artifact to exactly one agent) dominates fine-grained locking: it is enforced at assignment time (cheap, auditable), it makes conflict *impossible* rather than *resolved*, and it maps to review boundaries (one agent = one PR = one reviewable unit). Locking still exists where unavoidable (a shared database row), but the default design moves conflicts out of runtime and into planning. The OpenAI essay's per-worktree pattern is exactly this: parallel work made safe by *structural separation*, not synchronization ([SOURCES.md #1](../../research/SOURCES.md)).

### 4.3 Handoffs

Agents hand work to agents (planner → worker, coder → reviewer, initializer → coder). A handoff is a *protocol*: (1) the artifact being transferred, (2) the state description (done/in-progress/blocked), (3) the acceptance criteria that travel with it, (4) the channel (queue/file/field). Verbal handoffs ("I told the other agent what to do, it will handle it") are not handoffs — they are prayers. MiniHarness models the durable version: `Handoff` records (Module 05) and guarded task inventories (Module 13) — an *initializer* pattern extended to a team.

The field's sharpest framing for where these systems die: **coordination failures live at the handoff layer, not inside the agents.** Each agent, tested alone, passes; the system still fails — lost state at the seam, ambiguous ownership ("I thought the reviewer had it"), unbounded cross-agent retries, criteria that traveled without the artifact. Diagnose the seam, not the node:

| Seam failure | Symptom | Seam fix |
| --- | --- | --- |
| Lost state | receiver re-does or skips work | handoff record is durable state, not a message (Module 05) |
| Ambiguous ownership | two agents write the same artifact | ownership in the handoff contract, enforced by the workspace (§4.2) |
| Criteria dropped | receiver "completes" to its own standard | acceptance criteria travel *inside* the handoff (Module 09 criteria are the contract) |
| Unbounded retries | agents ping-pong a failing item between them | per-handoff retry budget + escalation to a human (Module 02 budgets, §4.4 above) |

A handoff with all four fixes is a *state transition between owners* — which is exactly a workflow state machine whose states carry an `owner` field (Module 07 §4.6): the handoff layer and the workflow layer are the same machinery, which is why production systems checkpoint both.

### 4.4 Deadlock and the §3 answer

Ranking: **(c) ownership > (a) lock ordering > (b) timeout** — the classic hierarchy, with agent-specific teeth:

- (c) **Ownership assignment** prevents the cycle from forming (agents never compete for the same resource). Prevention > detection.
- (a) **Global lock ordering** (always alphabetical) makes cycles impossible among those who follow it — but it is a *convention* every agent must obey, and prompt-injected or buggy agents don't read conventions. Enforce mechanically (the locking layer rejects out-of-order acquisition), not socially.
- (b) **Timeouts** detect and break deadlocks but waste the waiting work and hide the disease (production "recovers" forever while throughput decays). Necessary as a safety net, wrong as the design.

### 4.5 Coordination failure modes, catalogued

1. **Lost update** — two agents write the same artifact; last wins. Fix: ownership; else compare-and-swap with content hashes.
2. **Split-brain** — two agents both believe they own the task (e.g., after a coordinator restart). Fix: leases with expiry + single writer per lease; epoch numbers.
3. **Orphaned work** — agent dies, its claim never released. Fix: leases expire; work reassigns.
4. **Cascade skip** — Module 07's blocked steps, but cross-agent: one agent's failure silently starves another. Fix: explicit dependency graph + surfaced blocked statuses (verification sees them).
5. **Protocol drift** — natural-language coordination degrades ("the other agent kind of ignored my request"). Fix: handoffs as structured records, not vibes; deterministic checks on the artifacts.

### 4.6 When to use multi-agent at all

The honest evidence position: Anthropic poses single-vs-multi as an open question; the OpenAI build used long single agents with agent-to-agent *review* loops (a narrow, successful multi-agent pattern) rather than big fan-outs ([SOURCES.md #1, #2](../../research/SOURCES.md)). The pragmatic ladder:

1. One agent, one task — default; simplest to verify.
2. One agent + verifier/reviewer agent (cheap second opinion on artifacts).
3. Pipeline of specialists over *separate artifacts* (ownership-clean).
4. Parallel workers over disjoint files/worktrees + merge.
5. Free-form agent swarms — research-grade; the failure modes above all live here.

Each step up buys capability and pays in coordination. Pay only when the task shape demands it.

## 5. Architecture diagram

```mermaid
flowchart TD
    CO[coordinator<br/>assigns ownership] --> A1[agent 1<br/>owns: src/]
    CO --> A2[agent 2<br/>owns: tests/]
    CO --> A3[agent 3<br/>owns: docs/]
    A1 & A2 & A3 -->|pull next owned task| CO
    subgraph Shared[shared, guarded]
        INV[(task inventory<br/>leases + epochs)]
        LOG[(shared event log)]
    end
    A1 & A2 & A3 <--> INV
    A1 & A2 & A3 --> LOG
    LOG --> V[verifier<br/>invariants across artifacts]
```

## 6. Minimal runnable example

`examples/run_example.py` shows both sides of this module in miniature, deterministically:

1. **Concurrent tool execution done right** — independent tool calls from one agent run in a thread pool with per-tool serialization where needed (Module 04's idempotency flags respected), and results re-enter the trace in deterministic order.
2. **A coordination failure** — two "agents" (threads) race on a shared counter without ownership, then with ownership (assignment by key); the lost updates become visible counts before/after.

```bash
python chapters/module-11/examples/run_example.py
```

## 7. Realistic industry application

- **Per-worktree parallel agents** (the OpenAI essay; also how Codex-style cloud agents run concurrent sessions): structural isolation instead of locks.
- **Agent-to-agent review loops** — the "Ralph Wiggum loop": one agent self-reviews, requests agent reviews, iterates ([SOURCES.md #1](../../research/SOURCES.md)) — multi-agent as verification, not as swarm.
- **LangGraph / OpenAI Agents SDK handoffs**: productized agent-to-agent handoff protocols with structured state transfer (see [case studies](../../case-studies/)).

## 8. Failure scenario (watch it happen)

**Split-brain after restart:** the coordinator crashes and restarts; its lease table is empty but three agents still believe they own their claims — now two agents own `tests/`. The example's second half shows the *fix* live: epochs bump on restart, stale claims fail atomically (`lease.owner_epoch != current_epoch → rejected`), and the orphaned tasks reassign. The design lesson: ownership must be enforced by a mechanism that survives crashes (epochs/leases), not by polite bookkeeping in memory.

## 9. Debugging and recovery exercise

Trace: agent A `write_file(src/api.py)` ok; agent B `write_file(src/api.py)` ok (same turn!); verification fails "API surface changed in ways no agent claims." Diagnose; name the mode; fix at two layers.

<details><summary>Check your diagnosis</summary>

Mode 1 from the catalogue: lost update — both agents wrote `src/api.py`; A's work is gone (last-writer-wins), and *neither* trace lies (each saw their own write succeed) — the shared event log is the only place the overlap is visible. Fixes: coordination layer (ownership assignment: `src/` belongs to exactly one agent or one epoch), verification layer (content-hash precondition on writes: refuse writes based on stale reads — compare-and-swap semantics).
</details>

## 10. Trade-offs and alternatives

| Decision | Upside | Cost |
| --- | --- | --- |
| Ownership assignment | Conflicts impossible; auditable | Needs a coordinator (itself a failure point) |
| Locking (fine-grained) | Flexible sharing | Deadlocks, conventions ignored, retry storms |
| Lease + epoch (crash-safe ownership) | Survives restarts | Clock/lease tuning; reassignment latency |
| Message queue between agents | Durable, replayable, decoupled | Latency; ordering work; infra |
| Shared files + event log | Zero infra (this repo's style) | Polling; race-prone without CAS |
| Single long agent instead | Simplest verification | No parallelism; context ceiling (Module 13) |
| Agent swarm | Max parallelism | All failure modes; verification nightmare |

## 11. Security considerations

1. **Every agent is an injection surface**: an agent reading another's output inherits untrusted content; one compromised agent in a pipeline can poison shared state for all — contain blast radius per-agent (own workspace, own credentials).
2. **The coordinator is a privilege broker**: whoever controls assignment controls what every agent can touch; protect assignment metadata like configuration.
3. **Cross-agent channels are exfil channels**: handoff records and shared logs carry data between trust domains — mark and audit them like any boundary.
4. **Leases must authenticate**: a forged lease claim is a takeover; ownership assertions require identity (per-agent credentials), not just names.

## 12. Common mistakes

1. "They'll coordinate naturally — they're both smart models." Natural-language coordination is best-effort at best.
2. Shared mutable artifacts with no ownership; relying on luck and merge.
3. Handoffs as chat messages instead of structured records with criteria attached.
4. Timeout as the deadlock *strategy* instead of the safety net.
5. One shared event log, no correlation ids — the only forensic artifact becomes unusable.
6. Jumping to swarms because it demos well, before ownership-clean pipelines were tried.
7. No epoch/lease mechanism — split-brain waiting to happen.

## 13. Interview questions

[interview-prep.md](interview-prep.md).

## 14. Active recall and practice quiz

[quiz.md](quiz.md).

## 15. References

Code: [`harness/executor.py`](../../harness/executor.py) (ordering), Lab 14's coordination primitives. Case studies: [LangGraph](../../case-studies/langgraph.md), [OpenAI Agents SDK](../../case-studies/openai-agents-sdk.md) (handoff primitives), [Codex](../../case-studies/openai-codex.md) (agent-to-agent review). Primary: [SOURCES.md #1, #2](../../research/SOURCES.md) (single vs. multi as open question; review loops).

## 16. Completion criteria

- [ ] Answered the five distributed-systems questions for a multi-agent design you sketched
- [ ] Demonstrated a lost update and fixed it with ownership (example + Lab 14)
- [ ] Explained why ownership > ordering > timeout, and the epoch/lease trick
- [ ] Named all five coordination failure modes with their fixes
- [ ] Scored ≥ 8/10 on the quiz
