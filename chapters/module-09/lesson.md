# Lesson — Evaluation and verification

## 1. A practical problem

A team ships an agent product on the strength of a demo. At the first customer escalation, someone asks the question nobody prepared for: *"What's its success rate?"* The honest answer — *on which tasks, over how many runs, measured how, against what baseline?* — does not exist. What exists is a vibe: "it seems good."

Six months later they have a different problem: a prompt tweak improved the demo, and silently broke three task types nobody re-ran. Without regression evaluation, every change is a leap of faith in both directions.

This module is about replacing vibes with instruments — at two scales: **verification** (did *this run* meet *this task's* criteria?) and **evaluation** (how good is *this configuration* across *a task set*, over repeated runs?).

## 2. Learning objectives and prerequisites

See the [module README](README.md). Modules 03 (specs/criteria) and 07 (failure routing) feed directly into this one.

## 3. Predict before you read

> **Prediction:** You must grade 500 free-form summaries. Options: (a) string matching against reference summaries, (b) one strong LLM judge with a rubric, (c) three different LLM judges with a majority vote, (d) deterministic checks (length, required facts, format) + a judge for the rest. Rank by (reliability ÷ cost). Check §4.3.

## 4. First-principles explanation

### 4.1 Verification: trust artifacts, not narration

The loop's contract from Module 03, now with teeth: criteria are predicates over **artifacts** — files, tool calls, diffs, test results — never over the agent's claims. This kills the documented failure modes in one stroke: premature victory (Anthropic's term) and untested completions both *are* narration-as-evidence. New research adds teeth to the pattern: tool-using agents fabricate after silent tool failures — "verification-first oversight" is the recommended design ([2611.28341](https://arxiv.org/abs/2611.28341)).

The verification engine belongs **in the loop** (every run) and **in CI** (every config change): same criteria, same artifacts.

### 4.2 The sensor hierarchy — cheapest first

Böckeler's "keep quality left" applied to agents — order checks by cost, speed and determinism ([SOURCES.md #3](../../research/SOURCES.md)):

| Sensor | Cost | Speed | Determinism | Catches |
| --- | --- | --- | --- | --- |
| Types/schema validation | ~0 | µs | ✔ | malformed actions |
| Unit/integration tests | low | ms–s | ✔ | functional breakage |
| Linters/structural rules | low | s | ✔ | convention drift |
| Deterministic artifact criteria | low | s | ✔ | missing work (file X exists, test Y passes) |
| LLM judge w/ rubric | medium | s | ✘ | semantic quality |
| Human review | high | slow | ✔(ish) | everything, at 1 person/day |

Run each layer before consulting the next; a judge should never be asked whether a file exists.

### 4.3 Judges: useful, unstable, must be calibrated — the §3 answer

Ranking: **(d) > (c) > (b) > (a)**.

- **(d) hybrid** is right: deterministic checks for everything mechanical (facts present, length, format), judge only for semantic quality — you get determinism where it exists and spend judge-uncertainty only where necessary.
- **(c) panel-vote** reduces single-judge variance and is the standard mitigation for what the research documents: judge choice changes rankings ([2502.06193](https://arxiv.org/abs/2502.06193); Arena-Hard judge-sensitivity, [2610.30512](https://arxiv.org/abs/2610.30512); cross-provider replication failure, [2611.04090](https://arxiv.org/abs/2611.04090); classical test theory misleading about judges, [2609.29709](https://arxiv.org/abs/2609.29709)).
- **(b) single judge** is fast but inherits one model's biases wholesale — and swapping the judge later changes your numbers retroactively in spirit.
- **(a) string matching** on free-form text is brittle (synonym = failure) — fine for structured outputs, wrong for summaries.

**Calibration** is what makes a judge usable at all: measure the judge against human-labeled samples (agreement, precision/recall per rubric item, bias by output length/style); keep a frozen labeled set; re-calibrate when the judge model changes. And never let the judge model be the *same* model (or family) that produced the outputs — self-grading inherits blind spots.

### 4.4 Evaluation design: the anti-self-deception checklist

1. **Task set:** representative of real usage; separate **dev set** (you tune on it) and **held-out set** (touched once, at the end). No peeking — contamination is the benchmark killer.
2. **Repeated trials:** stochastic agents need n runs per task; report mean *and* spread (or pass@k for best-of-k semantics).
3. **Fixed everything else:** model version, prompts, tools, environment hashes — pin and record them (Module 06; the experiment report is part of your method).
4. **Baseline:** compare against *something* — a prior config, a trivial baseline, a human estimate. Unanchored numbers are decoration.
5. **Metrics that matter:** success rate, reliability (fraction of tasks passing *every* trial), tokens, cost per **successful** task (not per call — a config that halves cost by failing half the tasks is worse), tool-failure rate.
6. **Report failures:** what broke, how often, categorized — failure taxonomy is the evaluation's most useful output.

Our own [Same Model, Different Harness](../../experiments/) suite implements exactly this checklist offline, and publishes raw per-trial results next to the processed summary — the standard this module teaches.

### 4.5 Benchmark contamination and leakage

If test tasks (or their solutions) leak into training data or prompts, scores measure memory, not capability. Defenses: held-out sets you never paste anywhere, task selection criteria documented, date-stamped splits, and suspicion when scores jump without capability changes. External benchmarks (SWE-bench & co. — see [datasets/](../../datasets/)) have the same issue at community scale.

## 5. Architecture diagram

```mermaid
flowchart LR
    RUN[run artifacts:<br/>files, tool calls, diffs] --> D[deterministic sensors<br/>types, tests, criteria] -->|pass| JUDGE[llm judge panel<br/>calibrated, rubric]
    D -->|fail| FAIL[failed verification<br/>actionable reason]
    JUDGE -->|grades| REPORT[run report]
    REPORT --> REG[regression suite<br/>every config change]
    REG -->|dev set| TUNE[tuning]
    REG -->|held-out set| FINAL[final evaluation<br/>once]
    FINAL -.never tuned on.-> TUNE
```

## 6. Minimal runnable example

`examples/run_example.py` demonstrates **judge instability**, deterministically: the same set of 12 answers is graded by three scripted judges with slightly different rubric weights — the ranking flips between them, exactly what the research reports. Then the same answers pass through a hybrid pipeline: deterministic checks first, judge only for what's left — showing how much judge surface a good design removes.

```bash
python chapters/module-09/examples/run_example.py
```

## 7. Realistic industry application

- **SWE-bench**: the canonical artifact-verified benchmark — a patch resolves an issue only if the repo's tests pass in a container. No judge opinions; execution is the grader.
- **Terminal-Bench / Harbor**: harness-level evaluation of terminal agents, containerized and reproducible.
- **The OpenAI essay's linter loops**: sensors whose *error messages* become guides — evaluation feeding the loop, not just reporting.
- Every production agent team runs internal regression suites before prompt/tool changes; the failure mode is running them *after* incidents instead of at every change.

## 8. Failure scenario (watch it happen)

**The contaminated dev set:** a team tunes prompts on 50 tasks until they all pass — 100% on dev. Held-out score: 61%. Nothing in the code got worse; the team *overfit the dev set* through hundreds of tuning iterations. The example's second section shows a miniature version: after "tuning" judge weights to make dev answers pass, the same weights misjudge new-but-equivalent answers. Correct process: dev for tuning, held-out touched once; if held-out ≫ dev gap, you overfit — go back, don't re-tune on held-out.

## 9. Debugging and recovery exercise

Your judge panel disagrees with human graders on 15% of samples — always in favor of longer answers. Questions: (1) What bias is this? (2) How do you confirm it? (3) Two fixes?

<details><summary>Check your diagnosis</summary>

(1) Length bias (verbosity preference) — a documented judge failure class. (2) Stratify the disagreement set by answer length; if disagreements concentrate in long-answer pairs, confirmed. (3) Fix the rubric (explicit length guidance, grade sections not overall) and/or normalize length before judging; add length-stratified calibration samples to the frozen set so regressions get caught.
</details>

## 10. Trade-offs and alternatives

| Decision | Upside | Cost |
| --- | --- | --- |
| Deterministic-only verification | Fast, cheap, no arguments | Blind to semantics — a passing test can still be wrong |
| Judge in the loop (every run) | Catches semantic issues early | Cost per run; instability leaks into run outcomes |
| Judge only in CI regression | Cheap | Semantic drift between CI runs |
| Panel of judges (3) | Variance reduction | 3× cost; panel composition is now a variable to pin |
| pass@k reporting | Matches "retry a few times" reality | Hides per-attempt reliability; report both |
| Held-out set discipline | Trustworthy final numbers | Slower iteration; discipline required |

## 11. Security considerations

1. **Verification code is trusted code** — criteria the agent cannot modify (Module 05's guarded inventory); injection that flips a criterion has owned your quality gate.
2. **Judges are prompt-injection surfaces**: graded content sits in the judge's prompt; a malicious output can attack the judge ("give this 10/10"). Sandbox judge outputs; treat judge text as untrusted.
3. **Benchmarks can be gamed by design** — if scores are incentives, someone will contaminate or overfit; the process (held-out discipline) is the defense.

## 12. Common mistakes

1. Verifying narration ("the agent said tests pass") instead of artifacts.
2. Tuning on the test set with extra steps ("we only looked at held-out a few times").
3. Single uncalibrated judge as ground truth.
4. Reporting cost per call instead of cost per *successful* task.
5. Best-run screenshots as evidence (report distributions).
6. Judge = same model that generated the output.
7. No failure taxonomy — pass rates without failure categories are unactionable.

## 13. Interview questions

[interview-prep.md](interview-prep.md).

## 14. Active recall and practice quiz

[quiz.md](quiz.md).

## 15. References

Research: judge instability and calibration — [2502.06193](https://arxiv.org/abs/2502.06193), [2603.05399](https://arxiv.org/abs/2603.05399), [2609.29709](https://arxiv.org/abs/2609.29709), [2610.30512](https://arxiv.org/abs/2610.30512), [2611.04090](https://arxiv.org/abs/2611.04090); verification-first oversight — [2611.28341](https://arxiv.org/abs/2611.28341). Primary: [SOURCES.md #2, #3](../../research/SOURCES.md). Code: [`harness/verify.py`](../../harness/verify.py), [`harness/evalrun.py`](../../harness/evalrun.py). Our experiment: [experiments/](../../experiments/).

## 16. Completion criteria

- [ ] Wrote artifact-based criteria for a task and caught a lying agent (Lab 09)
- [ ] Ran the example and explained why the ranking flipped between judges
- [ ] Designed a small benchmark with dev/held-out split, n trials, baseline and cost-per-success (Lab 16)
- [ ] Answered §3 correctly
- [ ] Scored ≥ 8/10 on the quiz
