# Module 09 — interview prep

Provenance: **ORIGINAL PRACTICE QUESTION** unless noted.

---

**Q1.** *(evaluation · mid · medium)* "How would you measure whether our agent got better this sprint?"

**Expected answer:** Define the task set (representative, split dev/held-out), run n trials per task with the pinned config (model, prompts, tools, environment hash), compare to the previous config as baseline; metrics: success rate, reliability (all-trials pass fraction), tokens, cost per successful task, tool-failure rate; report failure taxonomy. Same criteria run in CI so every prompt/tool change re-evaluates automatically.

**Rubric:** 3 = baseline + repeated trials + cost-per-success + regression in CI; 2 = "run the test set"; 1 = "the demo went well."
**Follow-up:** "Success went up, cost per success went up more. Ship?" (It's a judgment call — quantify the value per task; report both to the decision-maker.)

---

**Q2.** *(evaluation · senior · hard)* "Design a verification layer for an agent that fixes bugs in repos. What's checked, by whom, when?"

**Expected answer:** Per-run: patch applies cleanly (mechanical), targeted tests pass (execution — the SWE-bench insight: the repo's own tests are the grader), regression suite green, diff-scope criteria (touched only relevant paths), no test deletions (guarded criteria). In CI: whole-benchmark regression on config changes. By whom: deterministic checks for all of the above; judge only for "is the fix idiomatic" class semantics, calibrated and sandboxed. When: in-loop before any "done" is accepted (premature-victory defense), in CI on every change.

**Rubric:** 3 = artifact checks incl. no-test-deletion + loop and CI placement + judge role bounded; 2 = "run the tests"; 1 = "ask the model if it's done."

---

**Q3.** *(evaluation · mid · easy)* "What's wrong with using one LLM judge as the ground truth for output quality?"

<details>
<summary>Expected answer</summary>

Judges are non-deterministic, biased (length/style preferences), and ranking-sensitive: swapping the judge changes results (documented across Arena-Hard and cross-provider studies). Same-model self-grading inherits blind spots. Mitigate: calibrate against frozen human labels, use panels, report judge version with results, and keep judges only where deterministic checks cannot go.
</details>

**Rubric:** 3 = three concrete problems + mitigations; 2 = "judges are unreliable"; 1 = no awareness.

---

**Q4.** *(evaluation · senior · medium)* "Your judge panel disagrees with human graders on 15% of samples, all favoring longer answers. Diagnose and fix."

**Expected answer:** Length bias — confirm by stratifying disagreements by length; fix via rubric changes (explicit length guidance, per-section grading), length normalization, or length-stratified calibration sets; add a regression check for the bias. Bonus: re-run affected historical evaluations and flag the shift.

**Rubric:** 3 = confirmation method + two fixes + regression guard; 2 = "tell it not to like long answers"; 1 = "humans are wrong too."

---

**Q5.** *(evaluation · mid · medium)* [DERIVED FROM PUBLIC JOB REQUIREMENTS] "Implement `pass@k` correctly. What are the failure modes of naive implementations?"

**Strong sketch:**

```python
from math import comb

def pass_at_k(n: int, c: int, k: int) -> float:
    """Probability at least one of k samples (from n runs, c correct) passes."""
    if n - c < k:            # not enough failures to fill k samples
        return 1.0
    return 1.0 - comb(n - c, k) / comb(n, k)
```

Naive failure modes: estimating by sampling k of the n runs and averaging (high variance for small n); dividing c/n and calling it pass@k (that's pass@1); using it to hide per-attempt reliability (report both).

**Rubric:** 3 = unbiased estimator + at least two failure-mode calls; 2 = correct sampling approach; 1 = c/n.

---

**Q6.** *(evaluation · junior · easy)* "What is benchmark contamination, and what can you do about it?"

<details>
<summary>Expected answer</summary>

Test tasks/solutions leaking into training data or prompts — scores measure memory, not capability. Defenses: held-out sets never pasted anywhere, documented task-selection criteria, date-stamped splits, suspicion when scores jump without capability changes; for external benchmarks, prefer recently refreshed sets and report the benchmark version/dates.
</details>

**Rubric:** 3 = mechanism + held-out discipline + version reporting; 2 = "the model saw the test"; 1 = vague.

---

**Q7.** *(evaluation · senior · hard)* "You have budget for exactly one of: (a) doubling your benchmark size, (b) doubling trials per task, (c) hiring a human grader for a calibration set. Choose and justify."

**Expected answer:** Depends on the current bottleneck — strong default: (c) if the judge is uncalibrated (every other number is built on sand); (b) if stochastic variance dominates (huge CI on current results); (a) only if the task set underrepresents real usage. The interview-worthy move is naming the *measurement* that decides: current CI width, judge-human agreement rate, coverage analysis of the task set.

**Rubric:** 3 = conditional decision with the deciding metric named; 2 = fixed choice with reasoning; 1 = picks one arbitrarily.

---

**Q8.** *(evaluation · senior · medium)* "Your team tunes prompts until dev passes 100%, then held-out drops 20%. Process fix?"

**Expected answer:** The team overfit the dev set through tuning iterations. Process: cap tuning iterations against dev; rotate/refresh dev set slices; treat a large dev-vs-held-out gap as the overfit signal and stop; never re-tune on held-out (that moves the contamination, not the problem). Long-term: pre-register the final evaluation, keep held-out truly held (one touch), and add generalization checks (equivalence-class task variants).

**Rubric:** 3 = gap-as-signal + rotation + never-retune-on-held-out; 2 = "get more data"; 1 = "tune more carefully."
