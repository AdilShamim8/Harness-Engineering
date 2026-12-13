# Module 10 — interview prep

Provenance: **ORIGINAL PRACTICE QUESTION** unless noted.

---

**Q1.** *(observability · mid · medium)* "Design the observability stack for a 1,000-runs/hour agent service. What do you log, aggregate, alert on?"

**Expected answer:** Structured event log (task/turn/tool spans, correlation ids, token counts per call, error taxonomy dimension) shipped to a queryable store; metrics aggregated: success rate, reliability, tokens/task, cost per successful task, turns-to-completion, error rate by class and tool; alerts on SLO burn (success rate, cost anomaly), taxonomy-class spikes, budget-exhaustion rate; traces linked from every alert; sampling by interestingness (errors, slow, budget near-misses); retention + redaction policy for payloads.

**Rubric:** 3 = spans+taxonomy+cost-per-success+trace-linked alerts+retention; 2 = logs and dashboards; 1 = "we use Prometheus."
**Follow-up:** "An alert fires: cost per success up 40% overnight. Walk your morning."

---

**Q2.** *(observability · junior · easy)* "How do you debug an agent run that failed yesterday?"

<details>
<summary>Expected answer</summary>
Find the run by task id → replay the event trace → locate the first anomalous event → reconstruct the context the model saw that turn → classify by error taxonomy → fix the right layer → add a replay-based regression test.
</details>

**Rubric:** 3 = full workflow incl. context-as-seen and the regression test; 2 = "read the logs"; 1 = "rerun it."

---

**Q3.** *(observability · senior · hard)* "Log everything vs. sampling — argue the design for a cost-sensitive team."

**Expected answer:** Log structure always, payloads selectively: full events with typed metadata on every run; payload capture (prompts/responses) only for interestingness-sampled runs (errors, slow turns, budget near-misses, random baseline); encrypted at rest, retention tiers (hot 7d, cold 90d, anonymized forever). The trap to name: random sampling — the failure you need is in the 90% you dropped; and log-everything forever (cost + liability: traces are the exfiltration archive).

**Rubric:** 3 = interestingness sampling + tiering + liability framing; 2 = "sample 10%"; 1 = extremes.

---

**Q4.** *(production debugging · mid · medium)* "Success rate dropped from 84% to 71% over two days. Your debugging plan?"

**Expected answer:** Slice by error taxonomy, tool, task type, time — find the concentrated bucket (e.g., schema rejections on one tool after a prompt change); diff configs deployed in the window; replay representative failing traces; confirm root cause on a canary; fix + regression test. Discipline: before hypothesizing, segment — aggregate drops always hide a concentrated cause.

**Rubric:** 3 = segmentation-first method + trace verification + regression test; 2 = "check recent changes"; 1 = "rerun and see."
**Follow-up:** "The drop is uniform across all buckets — now what?" (Input drift: task mix changed, or upstream model/provider changed under you — check environment pinning.)

---

**Q5.** *(observability · mid · easy)* "What's a correlation id and why does an agent system need several levels of them?"

<details>
<summary>Expected answer</summary>
The key linking events of one unit of work. Agents need a hierarchy — session → task → turn → tool call — because debugging questions live at different levels ("this session lost money," "this turn repeated itself," "this tool call was slow"), and one flat id makes none of those slices queryable.
</details>

**Rubric:** 3 = hierarchy + per-level debugging questions; 2 = "it links logs"; 1 = trivia.

---

**Q6.** *(observability · senior · medium)* "Your team resists OTel as 'enterprise overhead.' What's the minimum you'd still insist on?"

**Expected answer:** The OTel-shaped *semantics*, not the vendor: typed events with span hierarchy (task→turn→tool), attributes for tokens/latency/model per span, exported as JSONL — portable to OTel later. Insist because: the schema is the contract for every future tool (dashboards, replay, regression tests); retrofitting instrumentation after code exists is 5× the cost.

**Rubric:** 3 = semantics over vendor + portability argument; 2 = "OTel is nice"; 1 = concedes instrumentation entirely.

---

**Q7.** *(production debugging · senior · hard)* [DERIVED FROM PUBLIC JOB REQUIREMENTS] "An agent sometimes takes 40 minutes for a 5-minute task. Intermittent, no errors. How do you catch it?"

**Expected answer:** Instrument first, then catch: per-turn spans with duration + token counts (slow runs show as turn-count inflation or per-call latency, or compaction loops — tokens climbing without progress). Add duration-based interestingness sampling (auto-capture full payload for slow runs). Then classify: retry storms (attempt counts), context compaction churn (compaction event frequency), queueing/starvation (span gaps), tool latency (per-tool p99). "Intermittent with no errors" is almost always budget/compaction or retry-shaped — the trace's event counts reveal it even when no error exists.

**Rubric:** 3 = instrumentation plan + the no-error pathologies named; 2 = "add timing logs"; 1 = "can't reproduce."

---

**Q8.** *(observability · mid · medium)* "Traces contain secrets the agent saw. What's your data policy?"

**Expected answer:** Redact known secret shapes at write-time (tokens, keys, PII); encrypt at rest; RBAC on trace reads; retention tiers with a purpose per tier; audit access to traces themselves; treat the trace store as the exfiltration archive it is. Never log full prompt/response by default — structured events with capped payloads.

**Rubric:** 3 = redact-at-write + retention/RBAC + exfiltration-archive framing; 2 = "encrypt it"; 1 = "logs are internal, it's fine."
