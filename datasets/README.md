# Datasets — benchmark catalog

Cards for benchmarks relevant to harness evaluation. All metadata observed 2026-12-13 via official sources (see [research/data](../research/data/)); licenses as stated by each project at that date. This repository does **not** redistribute datasets — we record licenses, schemas, acquisition instructions and limitations, and provide small reproducible experiment designs instead.

| Dataset | Domain | License (observed) | Card |
| --- | --- | --- | --- |
| SWE-bench | Real software issues | MIT | [swe-bench.md](swe-bench.md) |
| Terminal-Bench | Terminal execution | site terms (tbench.ai) | [terminal-bench.md](terminal-bench.md) |
| Harbor | Harness evaluation framework | Apache-2.0 | [harbor.md](harbor.md) |
| τ²-Bench | Tool/API interaction (dual-control) | MIT | [tau2-bench.md](tau2-bench.md) |

Categorization: real issues (SWE-bench) · terminal execution (Terminal-Bench) · tool/API interaction (τ²-Bench) · harness framework (Harbor). Each card documents acquisition, evaluation method, and limitations; experiments on real benchmarks are **NOT RUN** in this repo (no paid API / heavy execution environment) with reproduction commands provided.
