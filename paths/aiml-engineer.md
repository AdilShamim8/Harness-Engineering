# AI/ML engineer path — from prompts to harnesses

**Who this is for:** You work with models daily — prompting, fine-tuning, evals. You have seen great model output turn into an unreliable product. This route takes you from model-centric to system-centric thinking.

**Time estimate:** ~40 hours over 5–7 weeks.

## The route

| Order | Module | The shift it gives you | Effort |
| --- | --- | --- | --- |
| 1 | [01 — Fundamentals](../chapters/module-01/README.md) | Where your work sits: prompt ⊂ context ⊂ harness | 3 h |
| 2 | [02 — Agent loops](../chapters/module-02/README.md) | The thing your prompts actually run inside | 4 h |
| 3 | [03 — Specs and context](../chapters/module-03/README.md) | Context engineering as a discipline; the instruction hierarchy | 5 h |
| 4 | [04 — Tools, MCP](../chapters/module-04/README.md) | Structured outputs at system scale; MCP's promise and threat | 5 h |
| 5 | [08 — Security](../chapters/module-08/README.md) | Injection defense — includes the training-time research you may know (StruQ/SecAlign) | 5 h |
| 6 | [09 — Evaluation](../chapters/module-09/README.md) | Your eval instincts, hardened: judge instability is documented research here | 6 h |
| 7 | [12 — Economics](../chapters/module-12/README.md) | Cost per successful task — the metric your stakeholders live by | 4 h |
| 8 | [14 — Research](../chapters/module-14/README.md) | Ablation method; the open questions; where to contribute | 8 h |

## The mindset shifts

1. **You cannot prompt your way out of a systems problem.** "The model forgot" is usually "the harness never persisted it."
2. **Determinism is a design choice you make in the harness** (mock models, logical clocks) — even when the model is stochastic.
3. **Your judge is a component with known failure modes** — calibrate it like any other instrument.
4. **Benchmarks are harnesses too** — the methodology of Module 14 is how your eval work becomes trustworthy.

## Milestones

- [ ] Built a tool layer with schema validation (Lab 02) and watched model mistakes become one-step corrections
- [ ] Ran the judge-instability example and its hybrid fix
- [ ] Executed the miniature ablation and wrote a threats-to-validity section
- [ ] Read two papers from [research/SOURCES.md](../research/SOURCES.md) and connected each to a module concept
