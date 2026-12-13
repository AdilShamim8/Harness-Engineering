# Dataset card: SWE-bench

- **What:** real GitHub issues from 12 Python repositories; agent must produce a patch; graded by the repo's own tests passing in a container (execution as grader).
- **Source:** https://github.com/SWE-bench/SWE-bench (observed 2026-12-13: MIT, ~6.3k stars).
- **Acquisition:** official repository; per-task docker environments. Splits: lite/verified variants — check current documentation for version and split sizes before use.
- **Task schema:** issue text + repo snapshot + failing-to-pass test ids.
- **Evaluation:** test execution in container (pass/fail per task); report resolution rate.
- **Limitations:** contamination risk (public issues may leak into training); Python-only origin; environment build cost; license per-repo caveats for code.
- **Use here:** [Module 09](../chapters/module-09/lesson.md) grader design; [Capstone A](../capstones/a-coding-agent/README.md) shape. Real-subset experiment: NOT RUN (needs hosted model + docker); reproduce: adapt `experiments/run_experiments.py` with SWE-bench loader + `HostedProvider`.
