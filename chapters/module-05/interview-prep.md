# Module 05 — interview prep

Provenance: **ORIGINAL PRACTICE QUESTION** unless noted.

---

**Q1.** *(memory/persistence · mid · medium)* "Your agent dies mid-task. Design what survives."

**Expected answer:** Event log (append-only, source of truth); checkpoints of volatile state (context, pending steps) written before risky ops; task inventory with guarded statuses (pass-only updates); handoff record (progress, next step, files changed). Resume = fresh context + checkpoint + inventory, tested with an actual interrupt-resume test.

**Rubric:** 3 = all four artifacts + log-as-truth rule + tested resume; 2 = "save state to disk"; 1 = "retry the task."
**Follow-up:** "Which artifact wins on disagreement and why?" (The log; caches must be derivable from it.)

---

**Q2.** *(memory/persistence · senior · hard)* "Defend or attack: 'just checkpoint the whole context window every turn.'"

**Expected answer (strong):** Attack — correctness is fine but economics and brittleness fail: huge writes per turn (130k tokens), stale-reasoning trust on resume (a fresh session inherits old inferences instead of reality), and model/prompt upgrades make old contexts semi-useless. Defend narrowly: it is the *cheapest correct* design for short tasks where you have no inventory yet. Better: inventory + summary resume, with full checkpoints as a debugging artifact, not the resume mechanism.

**Rubric:** 3 = both correctness and economics + the fresh-context argument; 2 = "it's wasteful"; 1 = "it works."

---

**Q3.** *(memory/persistence · mid · easy)* "What is event sourcing and why does it suit agents specifically?"

<details>
<summary>Expected answer</summary>

Append every action to an immutable log; derive state by folding. Suits agents because their behavior is opaque and stochastic — the log is the only way to know what actually happened, replay it, diff two runs, and debug postmortems. Deterministic harnesses make byte-identical replay possible.
</details>

**Rubric:** 3 = fold semantics + at least two agent-specific reasons (replay/diff/audit); 2 = "record everything"; 1 = database talk.

---

**Q4.** *(memory/persistence · senior · medium)* "You discover checkpoints and the task inventory contradict (checkpoint says pending B, inventory says B passed). What happened, and what do you fix?"

**Expected answer:** A write happened between checkpoint capture and interruption — non-atomic state updates. The event log resolves the truth (replay to the checkpoint offset). Fix: make the inventory update and checkpoint capture one transaction (single write or defined ordering + reconciliation-on-resume from the log).

**Rubric:** 3 = root cause + log-based reconciliation + transactional fix; 2 = "resync them"; 1 = "trust the inventory."
**Follow-up:** "Where else in a harness does this 'two writes drift' bug appear?" (Context vs. tool state; cache vs. source; dashboards vs. logs.)

---

**Q5.** *(memory/persistence · mid · medium)* [DERIVED FROM PUBLIC JOB REQUIREMENTS] "SQLite vs. JSON files for agent state — what would you pick at 10 tasks/day, and what changes at 10M?"

**Expected answer:** 10/day: JSON files (human-readable, zero deps, git-diffable) — MiniHarness's choice. 10M/day: SQLite/Postgres — transactions for concurrent writers, indexes for queries, retention tooling, backup/restore. The event-log semantics stay the same; only the store changes.

**Rubric:** 3 = decision per scale + invariant that survives the migration; 2 = "SQL is more professional"; 1 = one-size answer.

---

**Q6.** *(memory/persistence · junior · easy)* "What is the difference between memory and state?"

<details>
<summary>Expected answer</summary>

State is the working set of the current task/session (context, pending steps); memory is information kept across sessions and tasks (facts, conventions, preferences). Memory informs; state executes.
</details>

**Rubric:** 3 = crisp split with examples; 2 = overlaps them; 1 = synonyms.

---

**Q7.** *(security · senior · medium)* "Your event logs are requested by the debug team. What do you send?"

**Expected answer:** Not raw logs — they contain every secret the agent observed in tool results (tokens, PII, customer data). Redact/scrub at export, enforce retention policy, access control, and audit who read what. Replay is exfiltration: treat logs like credentials.

**Rubric:** 3 = treats logs as sensitive + concrete policy; 2 = "maybe redact"; 1 = sends the tarball.
**Misconception to catch:** "logs are just diagnostics."

---

**Q8.** *(memory/persistence · senior · hard)* "Design resumability for a multi-agent pipeline (planner → 3 workers → verifier) where any worker can crash."

**Expected answer:** Shared event log with per-worker streams; each worker checkpoints its own pending queue; idempotent step handlers keyed by (worker, step) so re-execution after a crash detects and completes-or-skips; verifier reads the log, not worker claims; a reconciliation pass on restart derives each worker's true position. Distinguish "at-least-once with idempotency" from "exactly-once" honestly.

**Rubric:** 3 = idempotent keys + log-based positions + verifier from log; 2 = "checkpoint each worker"; 1 = "use a queue."
**Follow-up:** "Which steps are safe to re-run in your current system, and who marked them?" (Idempotency flags on tools — Module 04.)
