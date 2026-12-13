# Experiments — Same Model, Different Harness

**Hypothesis:** harness configuration — not model capability — determines which failures are caught.

Run: `python experiments/run_experiments.py` (offline, deterministic, no API key).

- `tasks.py` — synthetic task definitions (honest-write, lazy-write) + scripted model behaviors. **Origin: synthetic, offline, deterministic mock model** — a method demonstration, NOT a frontier-model benchmark.
- `variants.py` — harness configurations A–E (minimal loop → combined harness).
- `run_experiments.py` — executes variants × tasks × trials; writes `results/raw.jsonl` (per-trial) and `results/summary.json` (processed).
- `report.md` — hypotheses, methodology, results, threats to validity.
- Hosted-model extension: **NOT RUN** (requires paid API credentials). Reproduce: set `HARNESS_ALLOW_NETWORK=1`, `HARNESS_MODEL_BASE_URL`, `HARNESS_MODEL_NAME`, and replace the `MockModel` in `variants.py` with `HostedProvider`.
