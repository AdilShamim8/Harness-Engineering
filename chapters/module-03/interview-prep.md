# Module 03 — interview prep

Provenance: **ORIGINAL PRACTICE QUESTION** unless noted.

---

**Q1.** *(context management · mid · medium)* "Design the context strategy for an agent that works in a 200k-repo where each task touches 3–5 files."

**Expected answer:** AGENTS.md map (~100 lines) in system context; retrieval tools (search, file read) so context is task-shaped; region budgets so a giant tool result cannot evict the system prompt or recent history; compaction with an action-ledger preserved; untrusted tier marking for repo/file content that could carry injection.

**Rubric:** 3 = all four mechanisms (map, retrieval, budgets, compaction) + untrusted marking; 2 = retrieval + budgets; 1 = "give it more context."
**Follow-up:** "What breaks first if the repo doubles in size?" (Retrieval quality, not context size.)

---

**Q2.** *(context management · junior · easy)* "Why is 'paste all the documents into the prompt' usually worse than giving the agent a search tool?"

<details>
<summary>Expected answer</summary>

Attention degrades with irrelevant content (lost-in-the-middle effects), costs scale per call, and the pile crowds out the agent's own work. Search keeps context task-shaped; the trade is that the agent must query well — which the spec supports.
</details>

**Rubric:** 3 = noise + cost + scaling; 2 = cost only; 1 = "search is faster."
**Follow-up:** "When *would* you paste everything?" (Small curated corpus; need for exhaustive cross-referencing; no retrieval infra.)

---

**Q3.** *(context management · senior · hard)* "Your agent's trace shows it re-calling `read_docs("spec-2.md")` right after a compaction event. Diagnose and fix."

**Expected answer:** Compaction dropped the observation of the earlier call, so the model cannot see it already read the file — statelessness caused by information loss. Fixes: never compact away the action ledger (scratchpad of completed calls), dedupe tool calls by argument set, or include "actions taken" in the compaction summary.

**Rubric:** 3 = mechanism + at least two fixes; 2 = "context lost it"; 1 = "model is dumb."
**Follow-up:** "Which fix do you implement first and why?" (Dedupe by argument set — cheapest, pure harness, no context changes.)

---

**Q4.** *(context management · mid · medium)* "Explain the instruction hierarchy. Where does a retrieved web page sit, and what does that force you to build?"

**Expected answer:** System prompt > repo files > user input > tool/file/web content (untrusted). A web page sits in the untrusted tier: its text is data; its "instructions" never execute. Forces structural separation (message channels, marked untrusted inputs) and injection defenses (Module 08; StruQ's structured queries separate instructions from data at the API boundary).

**Rubric:** 3 = full hierarchy + structural enforcement, not just "be careful"; 2 = hierarchy only; 1 = "sanitize the text."
**Misconception to catch:** "the model can tell the difference" — it cannot be relied on to; the harness must structure it.

---

**Q5.** *(context management · mid · hard)* "Compare deterministic (extractive) compaction versus model-summarized compaction. When would you pay for the model?"

**Expected answer:** Extractive: reproducible, free, fast — but loses nuance and cross-references. Model summarization: preserves meaning — but costs calls and determinism (two runs may diverge), and summaries can drift/hallucinate. Pay for the model when tasks are long, the dropped content is semantically dense, and you can accept (and test) the nondeterminism; keep an extractive fallback for budget emergencies.

**Rubric:** 3 = trade-off + determinism consequence + fallback design; 2 = "summarization is better"; 1 = no distinction.

---

**Q6.** *(agent architecture · mid · medium)* [DERIVED FROM PUBLIC JOB REQUIREMENTS] "Write the acceptance criteria for: 'the agent must refactor the export module without breaking the public API.'"

**Strong answer (sketch):**

```python
criteria = [
    Criterion("public API unchanged", lambda a: public_symbols(before) == public_symbols(after)),
    Criterion("tests pass", lambda a: run_suite("tests/test_export.py").passed),
    Criterion("diff touches only export module", lambda a: only_paths(a["files"], "src/export/")),
]
```

Key ideas: artifact-based (diff, test run), machine-checkable, no narration. Bonus: snapshot the API surface before the task.

**Rubric:** 3 = artifact checks + before-snapshot; 2 = "run the tests"; 1 = prose criteria ("the API should work").
**Follow-up:** "What if the task legitimately needs an API change?" (Criteria versioned with the task; change requires human gate.)

---

**Q7.** *(context management · senior · medium)* "AGENTS.md: 100 lines or 1,000? Argue both sides, then pick."

**Expected answer:** 100: bloat taxes every call; the model ignores what it cannot navigate; details belong in a progressive-disclosure docs tree (OpenAI's guidance). 1,000: fewer retrieval misses for small models; everything in one place for humans. Pick ~100-line map + docs tree + link-checked — with the caveat that the exact number matters less than the discipline (map-vs-encyclopedia).

**Rubric:** 3 = both sides + decision grounded in cost/legibility; 2 = one-sided; 1 = "longer is better/safer" without reasoning.

---

**Q8.** *(agent architecture · senior · hard)* "What context does a *fresh session* need to continue a long task productively — and what must it not need?"

**Expected answer:** Needs: task inventory (remaining work), progress record, next step, repo map, verification state. Must not need: the full raw history (that is exactly what compaction/checkpoint design avoids). This is Anthropic's long-running pattern (initializer agent + feature list + progress file) — the point is that the continuation package is engineered, not emergent.

**Rubric:** 3 = engineered package + why raw history is the wrong dependency; 2 = "save state somewhere"; 1 = "just use a bigger context window."
