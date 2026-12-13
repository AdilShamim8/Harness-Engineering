# Module 14 quiz — active recall

**Q1.** State the five rules of the ablation method.

<details><summary>Answer</summary>

One variable, everything pinned and recorded; repeated trials with spread; dev/held-out discipline; both metric families (effectiveness + economics); raw results committed and regenerable.
</details>

**Q2.** What are the five configurations of the flagship experiment, and what does each isolate?

<details><summary>Answer</summary>

A minimal loop; B structured tools + context management; C persistent state and recovery; D verification and policy controls; E combined. Each step adds one subsystem so the delta measures that subsystem's effect.
</details>

**Q3.** What does our experiment NOT claim, and why does the labeling matter?

<details><summary>Answer</summary>

Frontier-model performance — it uses a deterministic scripted mock on synthetic tasks: a demonstration of *method* (harness effects on identical behavior), not a leaderboard. Labeling keeps it honest (ADR-010); unlabeled, it becomes fabricated evidence.
</details>

**Q4.** Where does the knee of the curve typically sit in our executed runs, and what determines the knee in general?

<details><summary>Answer</summary>

At D (verification) for our task mix — the scripted dishonest agent is only caught by artifact criteria. In general: the knee is a function of the failure modes your tasks actually contain — component value tracks task shape.
</details>

**Q5.** Why is judge configuration a harness component that must be ablated?

<details><summary>Answer</summary>

Judge choice changes rankings (documented instability) — an evaluation with a different judge is a different experiment; report the judge config with the results or the numbers are irreproducible.
</details>

**Q6.** What is harness overfitting, and what defends against it?

<details><summary>Answer</summary>

Tuning the harness against a benchmark until scores measure the tuning, not capability. Defense: fresh/rotating held-out tasks, contamination discipline (Module 09), and reporting on tasks the optimizer never saw.
</details>

**Q7.** Your team's ablation shows E (full harness) below D on reliability. What are the three candidate explanations, and what do you check first?

<details><summary>Answer</summary>

Interaction effects (components actively hurt), task-mix mismatch (machinery is dead weight), budget starvation (overhead eats turns). Check first: failure taxonomy per config and per-task breakdown — which tasks flipped and why.
</details>

**Q8.** Why does the model-harness interaction research matter operationally?

<details><summary>Answer</summary>

Tool-calling quality scales with model capability (arXiv 2401.07324) — a harness tuned for one model may mistune another; re-ablate on model changes rather than carrying old conclusions forward.
</details>

**Q9.** What belongs in a threats-to-validity section, and who reads it first?

<details><summary>Answer</summary>

What could make the results wrong: task mix, mock model, small n, judge choice, pins drifting. Knowledgeable readers read it first — it is the fastest signal of whether the authors know what they are doing.
</details>

**Q10.** Name two security concerns specific to experiment infrastructure.

<details><summary>Answer</summary>

Benchmark runs execute untrusted task/model code — need isolation; raw results contain everything agents saw — redaction rules apply; plus: automated search games mis-specified criteria (criteria are security-critical).
</details>
