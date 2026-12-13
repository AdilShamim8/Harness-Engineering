# Experiment report — Same Model, Different Harness

**Status: EXECUTED (offline, deterministic).** Run: `python experiments/run_experiments.py` · Raw per-trial data: `results/raw.jsonl` · Processed: `results/summary.json`.

## Hypotheses (stated before results)

H1: A minimal loop without verification reports inflated success (it accepts claims).
H2: Adding artifact verification catches the scripted "lazy" agent, cutting reported success — a *drop* that reflects honesty, not degradation.
H3: Context/state/policy variants (B, C, E) do not change outcomes on these simple tasks; their value appears under pressure (compaction, interruption, misuse), not here.

## Method

- Model: deterministic scripted MockModel (same scripts across all variants).
- Tasks: 2 synthetic shapes × 3 trials × 5 variants. **Origin: synthetic, offline — a method demonstration, not a frontier-model benchmark.**
- Variant A runs criteria-stripped tasks (a minimal loop has no verifier); B–E run the full TaskSpec criteria.
- Metrics: success rate, turns, tokens, cost (mock = $0), cost per successful task.

## Results (actual execution, 2026-12-13)

| config | runs | pass | rate | avg turns | tokens |
|---|---|---|---|---|---|
| A-minimal | 6 | 6 | 100.0% | 3.00 | 576 |
| B-context | 6 | 3 | 50.0% | 3.00 | 576 |
| C-state | 6 | 3 | 50.0% | 3.00 | 567 |
| D-verify | 6 | 3 | 50.0% | 3.00 | 570 |
| E-combined | 6 | 3 | 50.0% | 3.00 | 579 |

**Reading.** H1 confirmed: A reports 100% because nothing checks the lazy agent's false claim — the naive-100% trap. H2 confirmed: every verified harness reports 50%, catching exactly the lazy task. H3 confirmed: B/C/E match D on these simple tasks (their subsystems are not stressed by this task mix — see threats).

## Threats to validity

1. **Mock model**: scripted behavior, not frontier reasoning — effects are harness-caught, not model-caused. Conclusions transfer to method, not to model rankings.
2. **Task mix (n=2 shapes)**: verification dominates because one task is an intentional liar; other mixes would stress compaction, state, policy instead.
3. **n=3 trials**: adequate only because runs are deterministic (identical trials observed); hosted-model extensions need larger n with spread reporting.
4. **Criteria identity**: variant differences are confounded with criteria presence (by design, stated in method).

## NOT RUN

Hosted-model extension (real LLM): **NOT RUN** — requires paid API credentials. Reproduce: set `HARNESS_ALLOW_NETWORK=1`, `HARNESS_MODEL_BASE_URL`, `HARNESS_MODEL_NAME`; swap `MockModel` for `HostedProvider` in `variants.py`; re-run `run_experiments.py` with larger n.
