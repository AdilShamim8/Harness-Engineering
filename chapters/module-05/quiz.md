# Module 05 quiz — active recall

**Q1.** Name the three layers of state and their lifetimes.

<details><summary>Answer</summary>

Short-term state (one session, volatile: context, pending steps), persistent memory (across sessions, disk: facts/conventions), derived state (recomputable any time: the event log folded).
</details>

**Q2.** What is the design rule when two state representations disagree, and what does violating it mean?

<details><summary>Answer</summary>

The event log is the source of truth; everything else is a cache. If representations can disagree, that is a bug — reconcile by deriving from the log (ADR-003).
</details>

**Q3.** What exactly does a MiniHarness checkpoint store?

<details><summary>Answer</summary>

Context messages, system prompt, scratchpad, pending steps, status/note — the volatile state — as a JSON snapshot (plus the implied event-log position).
</details>

**Q4.** Rank for resume-per-byte: full context window, event log, progress summary + inventory. Why?

<details><summary>Answer</summary>

Summary + inventory (fresh sessions need a small accurate ledger; Anthropic's finding) > event log (ground truth but heavy; use for audit/replay and to derive the summary) > full context (huge, brittle, trusts stale reasoning).
</details>

**Q5.** Why is "checkpoint before risky operations" the rule, not after?

<details><summary>Answer</summary>

The loss window is between the last checkpoint and the crash; before-risky checkpoints shrink that window to zero for exactly the operations most likely to go wrong.
</details>

**Q6.** What is a context reset, and why can it be a feature?

<details><summary>Answer</summary>

Deliberately dropping assembled context and rebuilding from the inventory/handoff. Fresh context + accurate small ledger beats 130k stale tokens; resets are the recovery move after compaction pressure and the mechanism of clean session starts.
</details>

**Q7.** What four artifacts make a session handoff?

<details><summary>Answer</summary>

Task inventory (statuses), progress record (with evidence pointers into the log), next step (one concrete action), files changed.
</details>

**Q8.** Your resumed agent redid work the first session finished. Name the two missing mechanisms.

<details><summary>Answer</summary>

The checkpoint handoff (context/pending steps) and the inventory check (items already passed). Either alone reduces waste; both prevent it.
</details>

**Q9.** Name two security concerns specific to checkpoint and log storage.

<details><summary>Answer</summary>

Checkpoints can contain secrets captured in context (scrub/encrypt); event logs replay to exfiltration (every secret the agent saw) — retention, redaction, access control.
</details>

**Q10.** What does `derive_state(log)` compute, and what guarantees its correctness?

<details><summary>Answer</summary>

A summary (turns, calls, errors, denials, final answer) folded from the append-only event log. Correctness comes from the log being complete and immutable — every meaningful action appended, none edited.
</details>

**Q15.** Why does every long-term memory entry carry provenance, and what does the poison guard refuse?

<details><summary>Answer</summary>

Provenance (run/task/tool/origin) keeps memory citable — without it, an old note nobody can source gets cited forever: hallucination with tenure. The poison guard refuses injection-shaped content ("ignore previous instructions") at write time: memory is the most durable place a poison payload can land, so it is refused at the door. Honest limit: shaped payloads only, same stance as redaction.
</details>

**Q16.** What five properties does a production long-term memory layer need beyond persistence?

<details><summary>Answer</summary>

Provenance (citable entries), expiry (tick-based TTL so stale facts do not lie), explainable retrieval (overlap/recency/frequency — a beginner can compute the score by hand), user isolation (A's retrieval never sees B's entries), and the right to forget (logged, complete deletion). All in harness/memory.py with tests.
</details>
