# Module 13 quiz — active recall

**Q1.** What are the initializer session's four deliverables?

<details><summary>Answer</summary>

init.sh (reproducible setup + smoke test), the feature inventory (structured, all initially failing), the progress record, and the first commit (clean git state).
</details>

**Q2.** Name the three documented failure modes of long-running agents and the pattern's counter to each.

<details><summary>Answer</summary>

One-shotting → one item per session + incremental progress; premature victory → guarded inventory, statuses only via verification; untested completions → human-style testing + clean-checkout acceptance.
</details>

**Q3.** Rank inventory formats by robustness against the agent: guarded JSON, free markdown, database — with reasons.

<details><summary>Answer</summary>

Guarded JSON > database > free markdown. Guards make weakening impossible by construction (pass-only updates); the model treats JSON structure as data (rarely overwrites it); markdown gets "tidied." Databases have the guards plus transactions but add setup; the safety is in the rules, not the storage engine.
</details>

**Q4.** List the five steps of the session routine, in order.

<details><summary>Answer</summary>

Ground truth first (pwd, git log, progress file) → read inventory, pick ONE item → run init.sh + smoke test (catch inherited breakage) → implement + verify → guarded inventory update + progress note + clean-state commit.
</details>

**Q5.** Why is verification from a clean checkout mandatory for "done"?

<details><summary>Answer</summary>

The working tree can pass while main is broken (inherited breakage, local edits): only a from-scratch run of the full suite proves the artifacts — "done" is a property of the artifacts, not the working tree.
</details>

**Q6.** Progress file says done; git has no commit; inventory says todo. Rank trust and recover.

<details><summary>Answer</summary>

git (durable) > inventory status > progress note (aspirational). Recovery: work never landed; rebuild from main, re-verify, commit; fix process by making status updates transactional with commits (hash in the progress note).
</details>

**Q7.** What does the OpenAI build add to the Anthropic pattern?

<details><summary>Answer</summary>

The long-single-session variant: per-worktree bootable apps (clean state resets), ephemeral local observability the agent itself queries, teaching linters, and recurring "garbage collection" agents paying down tech debt continuously.
</details>

**Q8.** Why exactly one item per session?

<details><summary>Answer</summary>

The context ceiling: sessions that nibble many items do none of them verifiably; one item fits context, verifies cleanly, and hands off cleanly.
</details>

**Q9.** What does "clean state" mean, and what does it buy the next session?

<details><summary>Answer</summary>

Mergeable to main: no major bugs, orderly docs, meaningful diff. The next session starts from truth (git log/progress match reality) instead of deciphering half-finished work.
</details>

**Q10.** Name two security concerns specific to long-running state.

<details><summary>Answer</summary>

The inventory is a trust boundary (only verification code may set statuses); inherited state is attack surface — poisoned workspaces/init scripts survive you (pin deps, verify, sandbox setup).
</details>

**Q15.** A checkpoint file is at schema version 5; your reader is at version 2. What is the correct behavior, and why is silent downgrade wrong?

<details><summary>Answer</summary>

Refuse loudly ("upgrade MiniHarness before loading it"). A newer file's fields are unknown to this reader — treating them as missing (silent downgrade) writes corrupt resumes that look valid. The version gap you cannot cross is the one you announce; a clear error beats a corrupted resume.
</details>

**Q16.** Why are checkpoint migrations append-only pure functions (dict→dict), and what does composing the chain buy?

<details><summary>Answer</summary>

Pure steps are independently testable and reviewable (each is one small, inspectable change); composition means a v0 file reaches the current version through the same chain every time — no bespoke v0→v2 shortcut that can drift from what a v0→v1→v2 path does. to_dict/from_dict round-trips prove no data loss.
</details>
