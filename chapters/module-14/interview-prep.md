# Module 14 — interview prep

Provenance: **ORIGINAL PRACTICE QUESTION** unless noted.

---

**Q1.** *(research · senior · hard)* "Your team shipped three harness changes at once and success improved. Design the follow-up experiment."

**Expected answer:** Un-bundle with an ablation: pin model/prompts/env/tasks, run the three changes individually plus combinations (at least a fractional factorial if full is infeasible), repeated trials (n≥3), report success + reliability + cost per success with spread; held-out task set for the final number; commit raw per-trial results. If time only permits one thing: revert-all baseline vs. current, then add changes back one at a time by expected effect size.

**Rubric:** 3 = ablation design with pins, trials, both metric families, held-out; 2 = "test each change"; 1 = "ship it, it works."
**Follow-up:** "Why not just A/B test on live traffic?" (Interaction with user behavior, no clean attribution of *which* change, ethical/blast-radius concerns on unvalidated bundles.)

---

**Q2.** *(research · mid · medium)* "Explain the difference between 'the harness improved our benchmark score' and 'the harness improved our product.'"

<details>
<summary>Expected answer</summary>
Benchmarks measure a fixed task set under fixed conditions — improvements can be tuning toward that set (overfitting) or judge configuration changes. Product improvement requires the dev/held-out discipline, traffic-slice A/B with *production* metrics (cost per successful task, human escalations), and re-verification when the model or task mix changes. The gap between the two numbers *is* the overfitting estimate.
</details>

**Rubric:** 3 = overfitting gap framing + production metrics; 2 = "benchmarks aren't real"; 1 = no distinction.

---

**Q3.** *(research · senior · medium)* "Walk me through the Same Model, Different Harness design. What can it legitimately conclude, and what can't it?"

**Expected answer:** Same scripted mock model across five configs (A minimal → E combined) on identical synthetic tasks, repeated trials; deltas attribute to harness components *given that model and task mix*. Concludes: method of attribution, harness-effect existence on controlled behavior, cost/turn patterns. Cannot conclude: frontier-model performance, real-world benchmark scores — labeled as method demonstration with mock + synthetic; hosted-model extension exists as a documented, runnable, NOT-RUN extension.

**Rubric:** 3 = crisp can/cannot boundary + honest labeling; 2 = describes the experiment without limits; 1 = "it proves harnesses matter."

---

**Q4.** *(research · mid · easy)* "Why report both success rate and cost per successful task in every experiment row?"

<details>
<summary>Expected answer</summary>
Because they trade off: any config can raise success by spending more (retries, stronger routing), and any config can cut cost by failing more. Neither number alone is decision-relevant; the joint metric (cost per success) plus reliability is what an economics-aware reader needs (Module 12's lesson, experimental form).
</details>

**Rubric:** 3 = trade-off + gaming argument; 2 = "costs matter too"; 1 = "success is what counts."

---

**Q5.** *(research · senior · hard)* "Automated harness search promises to optimize my harness for me. What questions do you ask before trusting it?"

**Expected answer:** What did it optimize (the metric — and is the metric what your product needs)? Against what task set (tuning set) — and is there a held-out it never saw? What's the search space (does it explore safety-relevant components like permissions)? Is the win stable across seeds/trials? Does it transfer across model versions? Mis-specified criteria + a search optimizer = a machine for gaming your own metrics. Demand the ablation of the optimizer itself.

**Rubric:** 3 = metric/task-set/security-space/transfer questions + gaming framing; 2 = "sounds promising, verify results"; 1 = adoption enthusiasm.

---

**Q6.** *(research · junior · easy)* "Your experiment's confidence intervals overlap. What do you report?"

<details>
<summary>Expected answer</summary>
"No significant difference" with the intervals shown — not a point-estimate ranking. If the decision needs a call, either gather more trials (power) or report the tie and decide on other criteria (cost, complexity). Fabricating certainty from overlapping intervals is the cardinal sin the module teaches against.
</details>

**Rubric:** 3 = honest tie + power option; 2 = report the means anyway with a caveat; 1 = pick the bigger number.

---

**Q7.** *(research · senior · medium)* "Threats to validity — name the four biggest for an agent harness experiment."

**Expected answer:** (1) Task-mix dependence — component value is a function of the failure modes present; (2) model dependence — findings may not transfer across models (tool-use capability scales); (3) judge dependence — evaluation config changes rankings; (4) small n / stochastic variance — especially with non-deterministic hosted models; plus environment drift between runs. Each threat gets a mitigation note (rotating held-out, re-ablation on model change, pinned judge, more trials).

**Rubric:** 3 = four threats with mitigations; 2 = generic "sample size"; 1 = "we were careful."

---

**Q8.** *(research · mid · medium)* [DERIVED FROM PUBLIC JOB REQUIREMENTS] "Given raw per-trial results for 5 configs × 20 tasks × 5 trials, write the aggregation. What statistics do you report?"

**Strong sketch:**

```python
import statistics as stats

def aggregate(rows):  # rows: [{config, task, trial, success, tokens, cost}]
    by_config = {}
    for row in rows:
        by_config.setdefault(row["config"], []).append(row)
    report = {}
    for config, runs in by_config.items():
        success_rate = sum(r["success"] for r in runs) / len(runs)
        per_task = {}  # reliability: tasks passing EVERY trial
        for r in runs:
            per_task.setdefault(r["task"], []).append(r["success"])
        reliable = sum(1 for t in t_ if all(t_[t])) / len(t_)
        # ... plus cost per success, token mean/stdev
    return report
```

Report: success rate, reliability (all-trials pass fraction), tokens mean±sd, cost per successful task — per config, with raw data linked.

**Rubric:** 3 = includes reliability + spread + cost-per-success; 2 = means only; 1 = counts.
