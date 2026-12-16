# Module 03 quiz — active recall

**Q1.** What are the three jobs of a task specification?

<details><summary>Answer</summary>

State the goal and constraints; carry repository knowledge (pointers, not encyclopedias); define acceptance criteria as machine-checkable predicates over artifacts.
</details>

**Q2.** What rule makes Anthropic's feature list a contract rather than a wish list?

<details><summary>Answer</summary>

The agent may only flip `passes` from false to true; it cannot remove, edit or reset entries — criteria the agent can weaken are criteria it will weaken. (MiniHarness enforces the same rule in `harness/inventory.py`.)
</details>

**Q3.** What should AGENTS.md contain, how long should it be, and why?

<details><summary>Answer</summary>

A table of contents: directory map, working rules, key commands, recovery pointers — roughly 100 lines. Detailed knowledge lives in a docs tree retrieved on demand (progressive disclosure). Bloat taxes every call; models ignore what they cannot navigate.
</details>

**Q4.** Order the instruction hierarchy tiers from highest to lowest precedence.

<details><summary>Answer</summary>

System prompt > repository files (AGENTS.md, specs) > user task input > tool output, file contents, web pages (untrusted data). Untrusted content never overrides trusted instructions.
</details>

**Q5.** Rank for reliability when finding one fact in 40k tokens of documents: paste-all, search tool, pre-summarize — and why?

<details><summary>Answer</summary>

Search tool (task-shaped, precise) > paste-all (attention noise, cost, ceiling) > pre-summarize (lossy and blind to task needs). Caveat: search requires the agent to know what to look for — hence specs.
</details>

**Q6.** What is the difference between uncontrolled context overflow and controlled compaction?

<details><summary>Answer</summary>

Overflow: the run dies at the window limit mid-task with no recovery — the "one-shotting" failure. Controlled compaction: the harness proactively shrinks history (drop-oldest + summary) under a budget, emits an event, and the run continues.
</details>

**Q7.** Why can compaction cause repeated tool calls, and what is the fix?

<details><summary>Answer</summary>

If compaction drops the observation of a past call, the model no longer sees that it already made it — the call looks new. Fix: never compact away the action ledger (keep a scratchpad of completed calls), or dedupe tool calls by argument set.
</details>

**Q8.** What are the context budget regions in MiniHarness, and what does a region limit buy you?

<details><summary>Answer</summary>

System, history, tool results, scratch. Region limits make overflow behavior explicit and region-scoped: a giant tool result truncates the tool region without evicting the system prompt or recent history.
</details>

**Q9.** A ticket from an external reporter is assembled into the agent's context. What tier is it, and why does it matter?

<details><summary>Answer</summary>

Untrusted — external text is a potential injection vector even when the task needs it. It must be marked and bracketed (and ideally its instructions never executed); specs assembled from external sources inherit the same risk.
</details>

**Q10.** What does "compaction laundering" refer to?

<details><summary>Answer</summary>

Summarizing untrusted content and thereby losing the untrusted marking — the summary enters the trusted tier. Summaries of untrusted data must stay marked untrusted.
</details>

**Q14.** Context isolation vs. instruction precedence: what does isolation prevent that precedence cannot?

<details><summary>Answer</summary>

Precedence resolves conflicts between contents; isolation prevents untrusted text from ever *taking the form* of an instruction (separate channels/roles, observations wrapped in delimiters). A forged instruction in a flat stream must be out-argued every turn (nondeterministic); an observation in the observation channel is structurally never command-shaped.
</details>

**Q15.** Your API exposes only one message role. How much of context isolation can you still build?

<details><summary>Answer</summary>

The structural half: explicit in-band delimiters (<observation>…</observation>) plus a receiver-side policy that never treats delimited text as instructions, and a permission gate that validates proposed actions against the task spec regardless of the message they came from. Imperfect vs. true channel separation — honest systems document that residual risk.
</details>
