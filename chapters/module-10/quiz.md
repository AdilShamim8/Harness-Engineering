# Module 10 quiz — active recall

**Q1.** What are the five observability questions an agent system must answer from stored data?

<details><summary>Answer</summary>

What did it do (trace), why did it fail (taxonomy + context at failure), what did it cost (tokens/time/spend), is it drifting (distributions vs. baseline), what did it see (context assembly per turn).
</details>

**Q2.** If you can add only one capability, which wins and why: full prompt dumps, structured trace with token counts, or a latency dashboard?

<details><summary>Answer</summary>

The structured trace with token counts — every other answer (replay, root cause, cost, drift, context debugging) derives from it. Prompt dumps are raw + leak-prone; a latency dashboard answers one question agents don't usually fail by.
</details>

**Q3.** Events, spans, correlation ids — define each in one phrase.

<details><summary>Answer</summary>

Event: one typed, ordered record of a meaningful action. Span: a grouping (task → turn → tool call) with timing. Correlation id: the key threading events of one task across processes and logs.
</details>

**Q4.** Name the six error-taxonomy classes from this module with one first response each.

<details><summary>Answer</summary>

Schema rejection (fix description/schema), transient tool error (retry policy), permission denial (check policy), loop pathology (dedup/escalate), budget exhaustion (decompose/resize), verification failure (criteria vs. artifacts).
</details>

**Q5.** Why is "errors: 1,204" a useless metric, and what replaces it?

<details><summary>Answer</summary>

No dimension to act on. Replace with error rate *by taxonomy class over time*, with trace links from each class — then "schema rejections tripled since Tuesday's change" becomes visible.
</details>

**Q6.** Describe the incident-to-regression-test loop.

<details><summary>Answer</summary>

Replay the failing run → first anomalous event → context-as-seen → classify by taxonomy → fix the right layer → add a replay/diff assertion (this run's signature must never recur / fixed signature must pass) → CI enforces it forever.
</details>

**Q7.** Why sample by interestingness rather than randomly?

<details><summary>Answer</summary>

The failure you need is probably in the unsampled 90%. Sample errors, slow turns, budget near-misses — the runs that teach — not uniform randomness.
</details>

**Q8.** What are the agent-specific additions to standard OTel instrumentation?

<details><summary>Answer</summary>

Token accounting per span (cost attribution), context-window size as a gauge (compaction pressure), tool-result size (the silent context killer), plus untrusted-content marking on spans.
</details>

**Q9.** Give two reasons logical clocks appear in MiniHarness traces alongside wall time.

<details><summary>Answer</summary>

Determinism: byte-identical replay and diffing (regression tests); de-synching from machine jitter makes two identical runs comparable — wall time stays available as a separate field for latency work.
</details>

**Q10.** Why is agent-facing observability a security question?

<details><summary>Answer</summary>

It must be read-only, and its outputs are untrusted: an injected payload reading the metrics feed is a new exfiltration channel; agent queries into observability must not become tools for data extraction.
</details>

**Q15.** Why must an agent SLO be built on *verified* task success, and what does the error budget license?

<details><summary>Answer</summary>

Agent-reported success measures the model's confidence, not the work — an SLO on it rewards false completions. Verified success (external criteria against artifacts) is the engineering number. The error budget is the sanctioned shortfall (e.g. 10% may fail per window): while budget remains, ship features; when exhausted, freeze and fix — it converts "is the agent good?" into "when do we act?".
</details>

**Q16.** In agent incident response, what agent-specific triage question has no classic-SRE equivalent?

<details><summary>Answer</summary>

Whether the task mix drifted. A success-rate drop with unchanged code can be a *harder task mix* (distribution shift), not a regression — the response is re-baselining the objective, not a rollback. Classic SRE assumes the workload is fixed; agent workloads drift by design.
</details>

**Q17.** An SLO dips on Tuesday only. Budget-burn alerting vs. point alerting — which fires, and why is that the right behavior?

<details><summary>Answer</summary>

Budget-burn alerting fires when the *cumulative* shortfall crosses a fraction of budget, absorbing single-batch noise; point alerting fires on any threshold cross and generates pager storms on probabilistic systems. The budget's job is exactly to separate "noise within license" from "sustained failure that spends the month's allowance".
</details>

**Q18.** What is a run_id, why must it be deterministic, and what does a resumed run do with it?

<details><summary>Answer</summary>

The first grouping key of agent observability: the identifier every event carries so logs from different runs can never be silently mixed. It must be derived from facts you control (task id + log position), never wall-clock or randomness — otherwise byte-identical replay breaks. A resumed run KEEPS the original identity (resuming is continuing the same run); a log with two ids is the detectable mixing bug (run_ids()).
</details>
