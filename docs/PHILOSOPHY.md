# Philosophy

The educational and engineering philosophy of Harness Engineering. It explains *why* the repository is shaped the way it is. Standards derived from it are enforced in [QUALITY-STANDARDS.md](QUALITY-STANDARDS.md).

## 1. The model is a component, not a system

An LLM is a function from context to tokens. Everything that turns it into an agent — the loop, tools, state, permissions, verification — is engineered. This is the field's core insight (Agent = Model + Harness), and it shapes the entire curriculum: we teach the engineered surface, because that is where reliability is won or lost.

## 2. Read → Do → Break → Perform → Review

The five-step learning loop, extended from the methodology of this repository ecosystem (originating in [System-Design-For-AI](https://github.com/AdilShamim8/System-Design-For-AI)):

1. **Read** the first-principles explanation.
2. **Do** the minimal runnable version.
3. **Break** it — inject the failure mode the concept defends against, and watch the failure.
4. **Perform** — run it under realistic pressure in the labs (interruption, concurrency, adversarial input).
5. **Review** — check against measurable completion criteria and self-test with active recall.

The **Break** step is what makes this a harness curriculum. Harness engineering is failure engineering: every subsystem exists because something specific goes wrong without it. Reading about prompt injection teaches less than watching a mock injection exfiltrate a fake secret through a tool call, then blocking it.

## 3. Determinism as a teaching instrument

MiniHarness's mock model is deterministic on purpose. When every trace is reproducible byte-for-byte, students can diff runs, replay failures, and build regression tests — the same skills production harness teams use. Determinism is also what makes our experiments honest: a repeated-run reliability measurement is meaningless on a non-deterministic baseline unless you run many trials, which we also do.

## 4. Evidence over vibes

- Claims link to verified sources in [research/SOURCES.md](../research/SOURCES.md).
- Experiments report sample sizes, raw results and threats to validity.
- Anything not run is labeled **NOT RUN** with the reason — never padded to look complete.
- Synthetic data is labeled synthetic. Mocks are labeled mocks. Simulated business tasks are never described as customer activity.

## 5. Offline by default

No API key should stand between a learner and the material. The core runs on the standard library alone; hosted-model adapters are optional, clearly separated, and never required by tests. This is also a security stance: the default configuration makes zero network calls.

## 6. Honest boundaries

The repository says what it does not do: no third-party leaderboard, no multi-language content yet, no hosted-model results, no claim of production readiness for teaching code. [PROGRESS.md](../PROGRESS.md) keeps a live inventory of limitations. Overclaiming is treated as a defect, not marketing.

## 7. The repository is its own case study

This project applies harness engineering to itself: instructions (AGENTS.md, this docs/ tree), constraints (quality standards), verification (CI, tests, registry validation), feedback (actionable error messages), recovery (execution plan, session log). If we cannot harness ourselves, we should not teach it.

## 8. Optimize to be worth starring

Not star counts — usefulness. A new visitor should be able to run the first lab in minutes, a teacher should be able to lift a module into a course, and a working engineer should be able to crib a pattern for their production harness. Those are the acceptance tests.
