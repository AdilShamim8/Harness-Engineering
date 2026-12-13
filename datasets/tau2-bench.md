# Dataset card: τ²-Bench (tau2-bench)

- **What:** dual-control conversational tool-use benchmark: agent + simulated user (both LLM-driven) interacting through APIs with policies; measures policy compliance and task success.
- **Source:** https://github.com/sierra-research/tau2-bench (observed 2026-12-13: MIT, ~2.6k stars).
- **Acquisition:** official repository; requires LLM access for the simulated user — paid API needed for full runs.
- **Task schema:** domain APIs + policy document + user goal.
- **Evaluation:** rule-based success + policy-violation checks (deterministic verification of conversational outcomes).
- **Limitations:** user-simulator model choice affects difficulty; API-cost per run; domain coverage as documented by the project.
- **Use here:** [Capstone B](../capstones/b-workflow-agent/README.md) shape (simulated enterprise env, clearly labeled); [Module 08](../chapters/module-08/lesson.md) policy-compliance testing.
