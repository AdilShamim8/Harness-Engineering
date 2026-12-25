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

**Q13.** Why is installing a third-party skill a different security act than adding a third-party library?

<details><summary>Answer</summary>

A library contributes *code* (runs when invoked, scope-limited); a skill contributes *instructions* that enter your trusted context on every task plus scripts that run with your permissions. Unreviewed, it is delegated prompt authority — the injection is built-in, not a bug to be triggered.
</details>

**Q14.** Ten skills, each with a ~1,000-token SKILL.md. Registry pattern vs. eager loading: what does each cost, and when does eager win?

<details><summary>Answer</summary>

Eager: ~10,000 context tokens every task, but zero selection logic and full cross-skill awareness. Registry: ~500 tokens of metadata; full text loads only for the selected skill(s) — and loses nothing for typical tasks where the model needs one. Eager wins only for tiny skill counts or tasks that genuinely touch most skills every time.
</details>

**Q15.** What rule makes skill *composition* safe, and why "never at call time"?

<details><summary>Answer</summary>

Compute the permission union of composed skills at composition time (when you declare the pipeline), with an explicit call graph and a depth cap. Computing unions lazily at call time means a nested skill can pull in permissions mid-run that no one reviewed — capability arriving where no decision was made.
</details>

**Q16.** What does the MCP discover handshake protect against, and why is calling-before-handshake refused in the reference client?

<details><summary>Answer</summary>

Version and capability mismatch: the server returns supportedVersions + capabilities (tools/resources/prompts); the client refuses to proceed if its protocol version is unsupported or no tools capability is advertised. Calling first would mean sending arguments in a format the server may not understand — mismatched peers produce silent misreads, not clean errors.
</details>

**Q17.** In the MCP bridge, what does the schema translation accomplish, and what trust stance travels with mounted tools?

<details><summary>Answer</summary>

MCP declares JSON-Schema (type/properties/required); MiniHarness's validator wants the flat {param: {type, required}} shape — the adapter translates so validation happens with the server's own declared constraints. Trust: mounted tools are third-party capability — descriptions entered your context from outside and outputs are untrusted data, exactly like any other external tool result (Module 08's boundary).
</details>
