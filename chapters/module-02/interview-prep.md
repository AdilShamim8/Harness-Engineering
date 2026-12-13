# Module 02 — interview prep

Provenance: all **ORIGINAL PRACTICE QUESTION** unless noted.

---

**Q1.** *(agent architecture · mid · medium)* "Walk me through one turn of an agent loop. Where do permission checks and budget checks happen?"

**Expected answer:** Context assembly under budget → model call → parse structured tool calls → permission gate per call → execute (validate, run, retry if idempotent) → normalized observation into context → event record → turn-budget check → next turn or final answer → verification against criteria.

**Rubric:** 3 = full pipeline with both guards placed correctly; 2 = pipeline with one guard misplaced; 1 = "it calls the model and runs tools."
**Follow-up:** "Which of those stages would you make asynchronous first, and what breaks?" (Tool execution — parallel calls; must not share mutable state, results need deterministic ordering.)

---

**Q2.** *(agent architecture · mid · easy)* "Your agent ran 62 tool calls and produced no answer. What went wrong and what would you change?"

**Expected answer:** No tool/turn budget; a ping-pong loop with non-actionable error observations. Fix: budgets, dedup/escalation on repeated identical calls, actionable error text, verification-driven termination.

**Rubric:** 3 = names missing budgets + loop pathology + concrete fixes; 2 = generic "add limits"; 1 = blames the model.
**Follow-up:** "How would you tell this apart from a legitimately long task?" (Trace analysis: identical arguments vs. progressing state; Module 10.)

---

**Q3.** *(Python/async · mid · medium)* "Why can't you just cancel an asyncio task mid-tool-call and call it done?"

**Expected answer:** Cancellation at an await point can leave shared state inconsistent and unpersisted; you lose the observation. Cooperative cancellation (check between steps, finish current tool, checkpoint) yields resumable state; hard cancel is the fallback for hung subprocesses.

**Rubric:** 3 = consistency + persistence + resumability concerns; 2 = "you lose work"; 1 = "asyncio cancel is fine."
**Follow-up:** "Where does the cancellation flag live, and who sets it?"

---

**Q4.** *(tool execution · senior · hard)* "Design the budget system for an agent that may run for six hours. What's the unit of budget?"

**Expected answer:** Layered: wall-clock deadline (outer), turn budget per phase, token budget per context window, per-tool call caps with unique-argument dedup, spend cap in currency. Budget exhaustion routes to a decision (decompose, summarize-and-continue, escalate) — not a crash. Ties into long-running patterns (Module 13, Anthropic's initializer/inventory design).

**Rubric:** 3 = layered budgets + explicit routing of exhaustion events; 2 = single budget; 1 = "timeout everything."

---

**Q5.** *(agent architecture · junior · easy)* "What are the possible terminal states of a well-designed agent run, and why is 'stopped' not one of them?"

**Expected answer:** completed, verified/failed_verification, failed (budget/error), interrupted. Ambiguous terminal states destroy reliability measurement — you cannot count failures you cannot name.

**Rubric:** 3 = enumerates with purpose; 2 = partial list; 1 = "done or not done."
**Follow-up:** "How do you distinguish failed_verification from failed in a dashboard?"

---

**Q6.** *(tool execution · mid · medium)* "A model keeps calling your search tool with identical arguments. The tool succeeds but never satisfies the model. Harness fix?"

**Expected answer:** Per-argument-set call cap with escalation; inject a memory of prior calls into context ("you searched X already — try Y or stop"); a scratchpad/state record of attempts; possibly a loop detector in the event log (repeating signatures).

**Rubric:** 3 = loop detection + behavioral intervention + memory; 2 = "limit calls"; 1 = "make the tool better."
**Misconception to catch:** fixing the tool when the pathology is loop-level statelessness.

---

**Q7.** *(agent architecture · senior · hard)* "Your CTO wants 'no hard limits — let the agent think as long as it needs.' Argue for or against, with specifics."

**Expected answer (strong):** Against blanket removal: budgets are not just cost control, they are *termination signals* that route work to decomposition or humans; without them the only termination is context exhaustion — the worst failure mode. For scoped exceptions: raise budgets on verified high-value pipelines with checkpoints and human-gated continuation.

**Rubric:** 3 = reframes budgets as routing, names context exhaustion as the alternative; 2 = cost argument only; 1 = agrees uncritically.

---

**Q8.** *(observability · mid · medium)* [DERIVED FROM PUBLIC JOB REQUIREMENTS — see interviews/README.md] "Given an event log with 10 identical tool_call events, script the diagnosis: which counters would you compute?"

**Expected answer (code sketch):**

```python
from collections import Counter

signatures = Counter(
    (e.data["name"], str(sorted(e.data.get("arguments", {}).items())))
    for e in log.events("tool_call")
)
repeats = {sig: n for sig, n in signatures.items() if n > 1}
# repeats > 1 with interleaved errors = ping-pong; with ok results = stateless re-query
```

Plus: turns-to-first-error, error taxonomy counts, tokens between repeated calls. This is exactly `derive_state()` in `harness/state.py` extended with dedup.

**Rubric:** 3 = working sketch + interpretation of both repeat types; 2 = counts only; 1 = prose only.
