# Module 04 quiz — active recall

**Q1.** What are the five parts of the tool contract in this course?

<details><summary>Answer</summary>

Name + description (the prompt surface), typed input schema, handler, `idempotent` flag, `risky` flag.
</details>

**Q2.** Rank safely-failing tool designs: generic command tool / narrow typed tools / mode+free-form-JSON. Why the winner?

<details><summary>Answer</summary>

Narrow typed tools > mode+JSON > generic. Typed parameters make invalid calls fail at the boundary with model-actionable messages; generic `run(command)` validates nothing, permissions nothing per action, audits nothing bounded.
</details>

**Q3.** Name the two failure classes in the tool gauntlet and what the model should do about each.

<details><summary>Answer</summary>

Permanent (unknown tool, schema violation): error observation, model must fix the call; no retry. Transient (handler exception): raises to the retry gauntlet; retries if idempotent, else surfaces as failure.
</details>

**Q4.** What three things does result normalization guarantee before output re-enters context?

<details><summary>Answer</summary>

JSON-safety (never crash assembly), truncation under the tool-results budget, error taxonomy (tool error vs. schema rejection vs. permission denial — each implies a different next action).
</details>

**Q5.** What is tool discovery, and in what sense is it prompt engineering?

<details><summary>Answer</summary>

Exposing name/description/parameters to every model call. Descriptions determine whether the model finds and chooses the tool — a bad description is a missing tool.
</details>

**Q6.** What does an MCP client do, what does an MCP server do, and what is the security catch?

<details><summary>Answer</summary>

Server exposes tools/resources over the protocol; the client inside the harness translates them into its tool registry. Catch: a new trust boundary — server output (including tool descriptions) is untrusted content that can carry injection.
</details>

**Q7.** Tool vs. skill — one sentence each.

<details><summary>Answer</summary>

A tool packages what the model can touch (a validated capability); a skill packages how to do something recurring (instructions + scripts). Your skills ride the trusted tier; third-party skills do not.
</details>

**Q8.** An agent calls `search_docs(query="agents", limit="many")` and gets `parameter 'limit' must be int`. The next event shows the identical call again. What is failing, and where is it fixed?

<details><summary>Answer</summary>

The model is not learning from observations — a loop pathology, not a tool problem. Fixed at the loop level (dedup/escalation on repeated identical failures, tool budget) or by a repair step; the tool's message was already correct.
</details>

**Q9.** Why is conservative idempotency marking a security matter?

<details><summary>Answer</summary>

A wrongly-idempotent tool gets silently retried after timeouts — duplicated side effects (double emails, double charges). Mark non-idempotent when in doubt.
</details>

**Q10.** Research finding on tool use and model scale (arXiv 2401.07324) — and its design implication?

<details><summary>Answer</summary>

Small LLMs are weak tool learners; tool-calling quality scales with model capability. Implication: typed, narrow interfaces and deterministic validation compensate for weaker models — the harness carries the difference.
</details>
