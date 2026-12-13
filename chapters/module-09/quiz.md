# Module 09 quiz — active recall

**Q1.** Verification vs. evaluation — one sentence each.

<details><summary>Answer</summary>

Verification asks "did *this run* meet *this task's* criteria" (artifact predicates, in-loop and in CI); evaluation asks "how good is *this configuration* across a task set over repeated trials" (benchmarks, regression suites).
</details>

**Q2.** Why must criteria be predicates over artifacts and not over the agent's narration?

<details><summary>Answer</summary>

Because narration-as-evidence *is* the premature-victory failure mode; and agents fabricate after silent tool failures (arXiv 2611.28341) — only artifacts (files, diffs, test results) are load-bearing evidence.
</details>

**Q3.** Order the sensor hierarchy by cost/determinism and give one thing each catches.

<details><summary>Answer</summary>

Schema/type validation (malformed actions) → tests (functional breakage) → linters (convention drift) → deterministic artifact criteria (missing work) → LLM judge (semantic quality) → human review (everything, at human cost). Cheapest first — "keep quality left."
</details>

**Q4.** Rank the 500-summaries grading options and say why the hybrid wins.

<details><summary>Answer</summary>

Hybrid (deterministic + judge for the rest) > panel vote > single judge > string matching. Hybrid spends judge-uncertainty only on semantics; panels reduce single-judge variance; string matching breaks on synonyms; single judges inherit one model's biases.
</details>

**Q5.** Three documented judge-instability findings from the research base.

<details><summary>Answer</summary>

Judge choice changes rankings (Arena-Hard sensitivity, 2610.30512); cross-provider replication fails when the judge is swapped (2611.04090); classical test-theory metrics can mislead about judges (2609.29709) — plus SE-task judge/human divergence (2502.06193) and dedicated judge-reliability harnesses (2603.05399).
</details>

**Q6.** What is judge calibration, concretely?

<details><summary>Answer</summary>

Measure the judge against a frozen, human-labeled set: agreement rate, per-rubric-item precision/recall, bias checks (length, style); re-measure when the judge model changes. Without it, judge scores are unanchored opinions.
</details>

**Q7.** Name the six-part anti-self-deception checklist for evaluation design.

<details><summary>Answer</summary>

Representative task set; dev/held-out separation; repeated trials with spread (or pass@k + per-attempt); pinned environment/model/prompts (recorded); a baseline; metrics that matter (success, reliability, cost per *successful* task) plus a failure taxonomy.
</details>

**Q8.** Dev score 100%, held-out 61%. What happened, and what is the correct next move?

<details><summary>Answer</summary>

Overfitting the dev set through tuning iterations. Correct move: accept the held-out number as the truth, improve generalization — never re-tune against held-out (that just moves the contamination).
</details>

**Q9.** Why is cost-per-call a misleading metric?

<details><summary>Answer</summary>

A config that halves per-call cost while failing half the tasks costs more per *successful* task — the metric that reflects actual value. Always derive cost per success (Module 12 operationalizes it).
</details>

**Q10.** Give two security concerns specific to evaluation infrastructure.

<details><summary>Answer</summary>

Verification code and criteria must be un-modifiable by the agent (else injection owns the quality gate); judges are injection surfaces (graded content sits in their prompt — sandbox outputs, treat judge text as untrusted).
</details>
