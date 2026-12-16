# Module 11 quiz — active recall

**Q1.** What are the five distributed-systems questions to ask of any multi-agent design?

<details><summary>Answer</summary>

Who owns this state? What happens on partial failure? How are concurrent writes serialized? What are the invariants (and who checks them atomically)? How do agents communicate — and what are that channel's failure modes?
</details>

**Q2.** Why does task ownership beat fine-grained locking for agents?

<details><summary>Answer</summary>

Conflicts become impossible rather than resolved; enforcement happens at assignment time (cheap, auditable); review boundaries map cleanly (one agent = one PR). Locking remains only where unavoidable.
</details>

**Q3.** What are the four parts of a real handoff protocol?

<details><summary>Answer</summary>

The artifact transferred; the state description (done/in-progress/blocked); acceptance criteria traveling with the work; the channel (queue/file/structured record). Natural-language "I told it what to do" is a prayer, not a handoff.
</details>

**Q4.** Rank deadlock fixes for agents: lock ordering, timeout, ownership — with reasons.

<details><summary>Answer</summary>

Ownership (prevents cycles forming) > ordering (cycles impossible *if obeyed* — but conventions must be enforced mechanically, not socially) > timeout (detects and breaks, wastes work, hides the disease — safety net only).
</details>

**Q5.** Name all five coordination failure modes with one fix each.

<details><summary>Answer</summary>

Lost update (ownership/CAS); split-brain (leases + epochs); orphaned work (expiring leases → reassign); cascade skip (explicit dependency graph, blocked statuses surfaced to verification); protocol drift (structured handoff records, deterministic artifact checks).
</details>

**Q6.** What is the epoch trick, and which failure does it kill?

<details><summary>Answer</summary>

A coordinator increments its epoch on restart; ownership claims carry the epoch they were granted under — stale-epoch claims are rejected atomically. Kills split-brain (two owners after restart).
</details>

**Q7.** What does the evidence actually say about single vs. multi-agent?

<details><summary>Answer</summary>

Anthropic poses it as an open question (thin evidence); OpenAI's build used long single agents plus agent-to-agent *review* loops — multi-agent as verification, not swarms. The pragmatic ladder starts at one agent and adds agents only when the task shape demands.
</details>

**Q8.** Why is "they're both smart models, they'll coordinate" a design error?

<details><summary>Answer</summary>

Natural-language coordination is best-effort, stochastic, and unauditable; ownership/leases/CAS are deterministic. Coordination must live in the harness's mechanisms, not the models' social skills.
</details>

**Q9.** Give two reasons the coordinator itself is a security-critical component.

<details><summary>Answer</summary>

It is the privilege broker (controls what every agent can touch); its assignment metadata must be protected like configuration. Leases must authenticate (per-agent identity) — a forged claim is a takeover.
</details>

**Q10.** What is the per-worktree pattern and which failure mode does it structurally remove?

<details><summary>Answer</summary>

Each agent task gets its own git worktree (separate checkout directory): parallel agents cannot conflict on a shared checkout; diffs are per-task audit trails. Removes lost updates at the file level by construction (OpenAI's documented pattern).
</details>

**Q19.** Why do multi-agent systems fail at the handoff layer rather than inside agents, and what does that imply about where to test?

<details><summary>Answer</summary>

Each agent typically passes isolated tests; the system fails in the seams — lost state, ambiguous ownership, dropped criteria, unbounded cross-agent retries. So tests must exercise *pairs+seams*: handoff records durable across restart, ownership enforced by the workspace, criteria traveling inside the handoff, retry budgets per handoff — not just node-level unit tests.
</details>

**Q20.** How is a durable handoff the same machinery as a workflow state machine?

<details><summary>Answer</summary>

A handoff is a state transition that also changes owner; give the state an owner field and the same transition table, checkpoint and replay apply (Module 07). Both are "position as a saveable, legal-transition-constrained value" — which is why production systems checkpoint the workflow and the handoff log together.
</details>
