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

Before any of the five questions can be answered, one mechanical fact must hold: **every event must say which run it belongs to.** That is the `run_id` — the first grouping key every observability pipeline applies, and the cheapest one to get right at the source. MiniHarness stamps a deterministic `run_id` (task id + log position, e.g. `task-a@0`) on every event in `harness/events.py`; a resumed run *keeps* the identity of the original run (resuming is continuing, not starting), and a log that somehow contains two ids is detectable with one call (`run_ids()` — the mixing bug becomes data, not a mystery). The rule that makes it safe: derive the id from facts you control (task, sequence), never from wall-clock or randomness — or byte-identical replay, the property the whole course leans on, breaks immediately.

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

Putting the backend picture in one line — where the telemetry *goes*: **emitter → three pipes.** Structured events ship to a log store (Loki/Elastic), spans and traces to a tracing backend (Tempo/Jaeger), and aggregates (rates, token totals, cost) to a metrics dashboard (Grafana). The harness owns only the emitter; the pipes are infrastructure. Book 4's companion code (public, inspected 2026-12-16) ships exactly this shape — a Loki logger plus OpenTelemetry/Tempo instrumentation — as its observability layer, which is the pattern's existence proof in a teaching codebase.

### 4.6 SLOs and error budgets for agent systems

**What problem are we solving?** "Is the agent good?" is not an engineering question. "Which number, over what window, must exceed what threshold, and what do we do when it doesn't" *is*. That is a service-level objective.

**Why the problem exists:** agent success is probabilistic and task-dependent; without a fixed objective, every stakeholder reads a different number (the demo's cherry-picked run, the support team's vibe, the eval's 82%) and arguments replace measurements.

**What happens without SLOs:** you cannot tell regressions from noise. A Tuesday dip in success rate might be model drift, a bad deploy, or Tuesday. Without a defined target and budget, nobody knows when to *act* versus when to *wait* — so teams oscillate between ignoring failures and firefighting them.

**The simplest mental model:** a trip odometer with a maintenance contract. The SLO is the contract ("verified task success ≥ 90% over 7 days"); the **error budget** is the allowed shortfall (10% of tasks *may* fail — that is 7.2 hours of full failure per month at 100% duty). The budget is *permission to be imperfect on a schedule*: while budget remains, ship; when it is exhausted, freeze features and fix reliability.

**How to define an agent SLO (the beginner path):** pick exactly one primary indicator first — *verified* task success (Module 09's external evaluation — never agent-reported). Then add supporting ones: latency (p95 wall-clock per task), cost per successful task, and tool-failure rate. For each: indicator, window, target, and the alert threshold. Example, computable from this repo's own experiment raw data (Lab 19 does it for real):

```
SLO: verified task success ≥ 2/3 of runs over each 45-run batch
error budget: 1/3 of runs may fail verified evaluation per batch
supporting: p95 latency < 2000ms · cost/success < $0.01 (mock: $0)
```

**Incident response for agents** is the runbook side of the same numbers: *detect* (budget burn alerts — not point alerts), *triage* (error taxonomy from §4.3: which class, which layer), *mitigate* (route around: disable the failing tool, switch model/route, tighten policy — the state machine from Module 07 makes "disable and resume" a transition, not a surgery), *learn* (replay the failing run, diff against the last good signature, convert the incident into a regression test — §4.4's loop). The novel agent-specific step: check whether the *task mix* drifted, not just the code — a "regression" that is really a harder Tuesday requires a conversation about objectives, not a rollback.

**Production trade-offs:** SLOs on probabilistic systems need longer windows than instincts suggest (single-run percentages are noise; batches are not). An error budget that is too tight halts feature work permanently; too loose hides real drift. And the indicator choice is politics: "agent-reported success" flatters the product; "verified success" embarrasses it. Choose before the first incident, when nobody is upset.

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
