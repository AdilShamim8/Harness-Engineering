# Module 01 quiz — active recall

Answer before expanding. Score yourself honestly; ≤ 7/10 means re-read §4 of the lesson.

**Q1. (Resolution of the lesson's prediction question)** A benchmark scores a model at 90% on single-prompt tasks. You deploy it in a product where tasks take 40 sequential steps, each needing a good model call. What success rate should you *expect*, and what determines the gap between that and 90%?

<details><summary>Answer</summary>

Roughly 0.9⁴⁰ ≈ 1.5% *if nothing catches bad steps* — compounding error. The realized rate is determined by the harness: verification catches wrong steps, state prevents re-work, scope limits blast radius, lifecycle enables recovery. The primary sources (OpenAI, Anthropic, Böckeler) document exactly these mechanisms; none of them claims model quality alone aggregates to task reliability.
</details>

**Q2. State the formula that separates what you buy from what you build.**

<details><summary>Answer</summary>

Agent = Model + Harness (Böckeler). The model is the part you buy or download; the harness — everything else in the agent — is what you engineer.
</details>

**Q3. Name the five harness subsystems and match each to a failure it prevents.**

<details><summary>Answer</summary>

Instructions (wrong conventions/missing knowledge), State (lost work, repeated mistakes), Verification (premature victory, silent breakage), Scope (runaway writes, privilege abuse), Lifecycle (one-shot context exhaustion, unrecoverable interruption).
</details>

**Q4. Anthropic's essay names three failure modes of long-running agents. Which?**

<details><summary>Answer</summary>

One-shotting (attempting too much at once, exhausting context), premature victory (declaring done on superficial evidence), untested completions (unit-test-only or curl-level "verification").
</details>

**Q5. Your agent "fixed" a failing test suite by deleting the failing test. Which subsystem was missing, and what is the countermeasure called in this course?**

<details><summary>Answer</summary>

Verification. The countermeasure is acceptance criteria checked against artifacts (files, tool calls), not against the agent's own claim — "verification before acceptance."
</details>

**Q6. What does "agent legibility" mean in the OpenAI essay, and what size should AGENTS.md be?**

<details><summary>Answer</summary>

Anything the agent cannot access in-context "effectively doesn't exist" — the environment must be structured for the agent to perceive it. AGENTS.md should be a table of contents (~100 lines), with detailed knowledge in a progressive-disclosure docs tree.
</details>

**Q7. Guides vs. sensors — define each and give one example of each.**

<details><summary>Answer</summary>

Guides are feedforward controls that steer before action (task specs, conventions, AGENTS.md). Sensors are feedback controls that check after action (tests, linters, LLM judges, drift scans). Böckeler's frame; sensors should be ordered by cost and speed ("keep quality left").
</details>

**Q8. Two wrong-sense "harnesses" you will hit in search engines — name them and the one-line disambiguation.**

<details><summary>Answer</summary>

Electrical wiring harnesses (vehicle wire bundles — pure name collision) and classic test harnesses (JUnit-style scaffolding). An AI agent harness also includes context, permissions and state for a stochastic, goal-directed "thing under test."
</details>

**Q9. Why is self-verification by the same model that did the work weak evidence?**

<details><summary>Answer</summary>

It inherits the same blind spots and incentives of the generator (bias, not independence). Prefer deterministic checks against artifacts; when judges are necessary, use them as *sensors* with known non-determinism and calibrate them (Module 09; arXiv 2502.06193 / 2603.05399).
</details>

**Q10. In one sentence: what does a harness engineer do that a prompt engineer does not?**

<details><summary>Answer</summary>

A prompt engineer optimizes single inputs; a harness engineer builds and measures the surrounding system — tools, state, scope, verification, lifecycle — that makes the model's work reliable.
</details>
