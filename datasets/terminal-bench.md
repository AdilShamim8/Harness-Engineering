# Dataset card: Terminal-Bench

- **What:** terminal task benchmark — agents execute multi-step shell tasks in containerized environments; metrics include solve rate and cost.
- **Source:** https://www.tbench.ai/ (official site; observed 2026-12-13). Runs through Harbor (below) as the harness runner.
- **Acquisition:** via the Terminal-Bench tooling/Harbor; per-task docker environments from official sources.
- **Task schema:** task description + container env + verification tests.
- **Evaluation:** automated test verification in the container.
- **Limitations:** site terms govern dataset use — review before redistribution; container resource requirements; task-suite versioning changes solve rates (pin versions in any report).
- **Use here:** [Module 06](../chapters/module-06/lesson.md) environment reproducibility; harness-vs-harness comparisons (our [experiments](../experiments/README.md) method).
