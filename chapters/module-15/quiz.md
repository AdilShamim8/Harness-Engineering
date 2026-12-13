# Module 15 quiz — active recall

**Q1.** Name the three capstones and the real-world system each mirrors.

<details><summary>Answer</summary>

A: reliable coding agent (SWE-agent/Codex shape). B: enterprise workflow agent with simulated CRM and transactional tool use (τ²-Bench shape). C: long-running research agent across sessions (Anthropic long-running pattern).
</details>

**Q2.** What five mandatory sections does every capstone include — and which one is forbidden to skip even for a demo?

<details><summary>Answer</summary>

Architecture document, threat model, evaluation methodology, failure scenarios, and "what production hardening would still be needed." The last one is mandatory — claiming production readiness without evidence violates this repo's standards.
</details>

**Q3.** State the five-part decision-defense structure.

<details><summary>Answer</summary>

Requirement (one sentence) → options (the real 2–3 alternatives) → decision + why (the constraint/evidence that decided) → cost (what you gave up, out loud) → re-decision trigger (what change would flip it).
</details>

**Q4.** Why do "the costs" and "the flip conditions" separate senior interview answers?

<details><summary>Answer</summary>

Almost nobody volunteers them; they demonstrate judgment (owning trade-offs) and engineering maturity (decisions as revisitable under new information) rather than memorized best practices.
</details>

**Q5.** Which capstone artifact impresses interviewers most, and why is it hard to fake?

<details><summary>Answer</summary>

The threat model + evaluation depth — it demonstrates exactly the judgment being hired (what can go wrong, how you know it works, where you don't know). Features and edge-case trivia are fakeable; threat models and honest evaluations are not.
</details>

**Q6.** What makes a capstone portfolio piece credible?

<details><summary>Answer</summary>

Public repo, runnable from a clean checkout, green CI, real executed experiments with raw results, a written postmortem of one injected failure and its fix. Interviewers can run it — evidence, not claims.
</details>

**Q7.** Your agent passed tests but reverted a security fix. What does your answer need, in order?

<details><summary>Answer</summary>

The five-part defense (criteria as guarded artifacts; the Anthropic non-weakening rule as the decider; the human-gate cost; the versioned-criteria flip) plus the incident process: trace, verification gap (add "security-relevant files unchanged"), regression test on the signature.
</details>

**Q8.** MiniHarness-based capstone vs. framework-based — what does each teach?

<details><summary>Answer</summary>

MiniHarness: the harness itself — integrable, tested, defensible internals. Framework: ergonomics of someone else's harness — you learn the framework, not the discipline, and can't defend internals in interviews.
</details>

**Q9.** Why is "building features before the evaluation exists" a capstone-killer?

<details><summary>Answer</summary>

Unmeasurable from day one: you cannot say whether any feature helped, and the interview question "how do you know it works?" has no answer. Evaluation-first is the course's method (Module 09) and the capstone's backbone.
</details>

**Q10.** What is the failure scenario of module 08's "unexplainable success," and what prevents it?

<details><summary>Answer</summary>

Passing everything in the interview but answering "why did you choose X?" with "the module said so." Prevented by treating your repo's decisions as decisions — the ADR format (requirement/options/decision/cost/trigger) exists to make every choice defensible.
</details>
