# Research-oriented path — harnesses as a study subject

**Who this is for:** Graduate students, research engineers, and practitioners who want to *measure* agent systems and contribute to the field's thin experimental literature.

**Time estimate:** ~37 hours over 5–6 weeks, plus your own experiment.

## The route

| Order | Module | Research relevance | Effort |
| --- | --- | --- | --- |
| 1 | [01 — Fundamentals](../chapters/module-01/README.md) | The literature's definitions and their sources | 3 h |
| 2 | [02 — Agent loops](../chapters/module-02/README.md) | The substrate every paper's system shares; determinism for reproducibility | 4 h |
| 3 | [09 — Evaluation](../chapters/module-09/README.md) | Judge instability literature ([2502.06193](https://arxiv.org/abs/2502.06193), [2603.05399](https://arxiv.org/abs/2603.05399), [2609.29709](https://arxiv.org/abs/2609.29709), [2610.30512](https://arxiv.org/abs/2610.30512), [2611.04090](https://arxiv.org/abs/2611.04090)) — the methodological backbone | 6 h |
| 4 | [11 — Multi-agent](../chapters/module-11/README.md) | The open single-vs-multi question and its experimental design | 5 h |
| 5 | [13 — Long-running](../chapters/module-13/README.md) | The documented patterns to test, extend, or challenge | 4 h |
| 6 | [14 — Research methods](../chapters/module-14/README.md) | Ablation design, threats to validity, overfitting — then the flagship suite | 7 h |
| 7 | Your own ablation | Reproduce or extend [experiments/](../experiments/) on a question you care about | 8 h+ |

## Research questions this repository's method equips you to attack

1. **Component sensitivity by task shape** — where exactly does each harness subsystem pay? (The knee of the curve as a function of failure-mode mix.)
2. **Judge configuration as a harness component** — how much reported-agent variance is evaluation-config variance?
3. **Single vs. multi-agent** — the question Anthropic poses openly, attackable with the ownership-clean pipeline designs of Module 11.
4. **Long-running patterns under degradation** — do initializer/inventory patterns hold when tasks fail at higher rates?
5. **Harness optimization transfer** — do automatically-searched harnesses transfer across model versions (the model-harness interaction)?

## Method commitments (non-negotiable for this path)

- Deterministic baselines where possible (byte-identical replay); stochastic runs reported with spread.
- Raw per-trial data committed with every analysis; reports regenerable by a third party.
- Threats-to-validity written before results are read.
- **NOT RUN** labels with reproduction commands for anything unexecuted (ADR-010).

## Milestones

- [ ] Re-derived every number cited in [experiments/report.md](../experiments/report.md) from raw data
- [ ] Ran your own ablation with pinned configs and committed raw results
- [ ] Wrote a 2-page research note in the report format (hypotheses → method → results → threats)
- [ ] Identified one gap in [research/gap-analysis.md](../research/gap-analysis.md) you could fill
