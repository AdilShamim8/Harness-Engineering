# Lesson — Observability and debugging

## 1. A practical problem

A customer reports: "the agent said it would take 5 minutes; it's been 40." You open the dashboard: the process is alive, CPU normal, no errors. Now what?

Without observability designed for agents, this is where debugging dies. With it, the sequence is: find the run → open its trace → see 63 tool calls, 41 of them the *same* search with the same arguments → see tokens climbing to the context ceiling → see one `tool_error` at the start that the observation text never addressed → done: a non-actionable error message caused a retry loop that budget drift let run. Twenty minutes of reading a trace replaces a day of print-statement archaeology.

The OpenAI essay describes agents running 6+ hours with local observability (logs, metrics queries) the agents *themselves* use — observability so good it becomes part of the harness ([SOURCES.md #1](../../research/SOURCES.md)).

## 2. Learning objectives and prerequisites

See the [module README](README.md). Everything here builds on the event log as source of truth (Modules 02, 05).

## 3. Predict before you read

> **Prediction:** You may add exactly one observability capability to a new agent: (a) full prompt/response logging, (b) structured event trace with token counts per call, (c) a latency dashboard. Which do you pick, and what does your choice force you to give up? Check §4.2.

## 4. First-principles explanation

### 4.1 The observability questions

Observability is being able to answer questions about a running system *from its outputs*. For agents, the questions are specific:

1. **What did it do?** (trace: ordered events with arguments and results)
2. **Why did it fail?** (error taxonomy, decision points, context at failure)
3. **What did it cost?** (tokens per call/task, wall-clock, spend)
4. **Is it drifting?** (distributions over time vs. baseline)
5. **What did it see?** (context assembly per turn — the debugging ground truth)

A design that cannot answer these from stored data is not observable, no matter how many dashboards it has.

### 4.2 Events, spans, metrics — and the §3 answer

**The §3 answer is (b)**: the structured event trace with token accounting. Reasoning: it is *the* artifact from which the others derive — replay (question 1), root cause (2), cost (3), drift stats (4), context debugging (5, if assembly events are recorded). Choosing (a) full prompt/response dumps gets you raw material with no structure — plus PII/secret retention liability. Choosing (c) a latency dashboard answers exactly one question, and not the ones agents fail by.

Structure the trace as **events** (one per meaningful action — MiniHarness's EventLog) organized into **spans** (a turn, a task, a session) with a correlation id per task and parent ids for nesting. Every event: `seq`, timestamp (logical clock for determinism — Module 02), `kind`, and a *typed payload* — not a log line to grep. Metrics are *aggregates over events*: tokens per task, tool-error rate by tool, turns-to-completion distribution, cost per successful task (Module 12).

### 4.3 Error taxonomy: the most valuable column

Classify every failure into a small, stable set — the diagnosis depends on it:

| Class | Example | First response |
| --- | --- | --- |
| schema rejection | bad arguments | fix tool description/schema |
| transient tool error | 429/timeout | retry policy, backoff, budget |
| permission denial | policy refusal | is the policy right? |
| loop pathology | repeated identical calls | budget, dedup, escalate |
| budget exhaustion | turns/tokens/context | decompose or resize |
| verification failure | criteria unmet | read criteria vs artifacts |

Dashboards that show "errors: 1,204" are useless; dashboards that show "schema rejections up 3× since Tuesday's prompt change" are the product.

### 4.4 Session replay and root cause

Replay is re-rendering the event log into a timeline (`harness/replay.py`); diffing is comparing two runs' event signatures (`diff_logs`, `assert_identical`). The debugging workflow: replay the failing run → find the first anomalous event → read the *context as the model saw it* at that turn → classify the error → fix at the right layer (loop? tool? prompt? policy?) → add a regression test that replays this signature. The last step is what converts incidents into tests — the same loop this repository's own CI runs on itself (our determinism tests *are* replay assertions).

### 4.5 OpenTelemetry-style instrumentation

The industry shape: spans with parent/child (session → task → turn → tool call), attributes for tokens/latency/model, exporters to any backend. The agent-specific additions our design makes first-class: token accounting per span (cost attribution), context-window size as a gauge (compaction pressure), and *tool-result size* (the silent context killer). Adopting OTel conventions early means your traces join your wider system's traces — the agent's 40 minutes become queryable next to the API's own latency.

## 5. Architecture diagram

```mermaid
flowchart LR
    L[event log<br/>source of truth] --> RP[replay / timeline]
    L --> DF[log diff / determinism assert]
    L --> AGG[metrics:<br/>tokens, latency, error taxonomy]
    L --> CTX[context-as-seen reconstruction]
    AGG --> DASH[production dashboards]
    RP -.-> RCA[root cause analysis]
    DF -.-> REG[regression tests]
```

## 6. Minimal runnable example

`examples/run_example.py` drops you into a debugging session: a run fails; the trace shows the pathology (non-actionable error → repeat loop → budget exhaustion). You walk the debugging workflow: replay → first anomaly → context-as-seen → classify → fix (the script applies the fix — an actionable error message — and re-runs: the same failure resolves in one turn).

```bash
python chapters/module-10/examples/run_example.py
```

## 7. Realistic industry application

- **Codex's 6-hour runs**: ephemeral local observability (LogQL/PromQL) as an agent-facing capability — the agent queries its own metrics to validate goals. Observability is harness infrastructure ([SOURCES.md #1](../../research/SOURCES.md)).
- **Production agent platforms** (LangSmith-class and OTel-based stacks): trace-first debugging is the product category.
- **This repository**: `EventLog` → replay → `assert_identical` determinism tests; the incident-to-test loop we teach, applied to ourselves.

## 8. Failure scenario (watch it happen)

**The unreadable dashboard:** metrics show a failure-rate spike; on-call stares at aggregate error counts for an hour before finding "the Tuesday prompt change" by memory. The fix is not more dashboards: it is the error taxonomy dimension on every metric, plus trace links from every alert (alert → task id → trace → context-at-failure). Observability is a *workflow*, not a wall of graphs: alert, trace, replay, classify, fix, regression-test.

## 9. Debugging and recovery exercise

From a trace: turns 1–3 normal; turn 4 `tool_error: FileNotFoundError` with observation `TOOL ERROR: FileNotFoundError: not in workspace: reports/q3.md`; turns 5–9: same call, same error; turn 10: `failed: turn budget exhausted`. Classify the failure(s), assign blame to layers, and write the fix list.

<details><summary>Check your diagnosis</summary>

Two distinct failures: (1) *tool UX*: the error message gives the model no action ("not found" ≠ "here's what exists — call list_files"); (2) *loop pathology*: identical failed calls were not deduplicated or escalated. Blame: observation text (tool layer) + missing dedup (loop layer) + budget set too high for a read task. Fixes: actionable error messages; dedup-by-arguments with escalation; per-argument-set call caps; regression test replaying this signature.
</details>

## 10. Trade-offs and alternatives

| Decision | Upside | Cost |
| --- | --- | --- |
| Full prompt/response dumps | total ground truth | Storage; PII/secret retention; unusable at scale without structure |
| Structured events only | Queryable, compact, replayable | Requires discipline in payloads |
| Sampling (log 10%) | Cost control | The failure you need is in the 90% — sample by *interestingness* (errors, slow turns), not randomly |
| Logical clocks (deterministic) | Byte-identical replay | No wall-clock in traces (keep both, separate fields) |
| OTel adoption | Joins wider system traces | Schema overhead; exporter plumbing |
| Client-side (agent-visible) observability | Agents self-correct | Trust: agent queries are read-only, and outputs are untrusted |

## 11. Security considerations

1. **Logs are the exfiltration archive** (Module 05): every secret the agent observed is in the trace. Redact at write, encrypt at rest, retention policy, access control.
2. **Trace links in alerts** must not leak payloads to everyone who can see the alert — RBAC on trace content.
3. **Agent-facing observability** must be read-only and untrusted-output-sanitized: an injected payload reading your metrics feed is a new exfil channel.
4. Prompt/response dumps are the highest-sensitivity artifact class — default to structured events with payload caps.

## 12. Common mistakes

1. `print()` debugging in a system that runs 10,000 tasks a day.
2. Log lines to grep instead of typed events to query.
3. Aggregate error counts without taxonomy — "errors: 1,204" answers nothing.
4. No correlation ids across session/task/turn — the trace can't be reconstructed.
5. Random sampling instead of interestingness sampling (errors, slow turns, budget near-misses).
6. Retention "forever" (liability) or "24h" (can't debug yesterday's regression).
7. Observability bolted on after the first incident instead of event-log-first design.

## 13. Interview questions

[interview-prep.md](interview-prep.md).

## 14. Active recall and practice quiz

[quiz.md](quiz.md).

## 15. References

Code: [`harness/events.py`](../../harness/events.py), [`harness/replay.py`](../../harness/replay.py), [`harness/accounting.py`](../../harness/accounting.py). Primary: [SOURCES.md #1](../../research/SOURCES.md) (agent-facing observability). Research: production benchmarking of evolving agents — [2609.21267](https://arxiv.org/abs/2609.21267).

## 16. Completion criteria

- [ ] Debugged a failing run from its trace alone (example + Lab 08)
- [ ] Defined an error taxonomy for a system you own and mapped real incidents to it
- [ ] Explained why (b) wins §3 and what the alternatives give up
- [ ] Converted one failure into a replay-based regression test
- [ ] Scored ≥ 8/10 on the quiz
