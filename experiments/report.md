# Experiment report — Same Model, Different Harness

**Status: EXECUTED (offline, deterministic).** Run: `python experiments/run_experiments.py` · Raw per-trial data: `results/raw.jsonl` · Processed: `results/summary.json`.

## Hypotheses (stated before results)

H1: A minimal loop without verification *reports* inflated success (it accepts claims) even though independently verified success is unchanged.
H2: The gap between agent-reported completion and verified success is exactly the lazy agent's false claim — one measure that separates the two makes the trap visible.
H3: Context/state/policy variants (B, C, E) do not change *verified* outcomes on these simple tasks; their value appears under pressure (compaction, interruption, misuse), not here.

## Method

- Model: deterministic scripted MockModel, bound per task — the lazy task runs the lazy script in every configuration.
- Tasks: 3 synthetic shapes × 3 trials × 5 variants — honest-write, lazy-write (the intentional liar), and patch-apply (shaped on the verified SWE-bench card: issue text, a change, the environment's criteria decide). **Origin: synthetic, offline — a method demonstration, not a frontier-model benchmark; the patch task demonstrates the *schema* on synthetic content, not a real SWE-bench subset.**
- **One external evaluation for every configuration** (`harness/evalrun.py` `ExternalEvaluator`): the same artifact criteria score every variant. Variant A additionally runs with the harness's own verification switched off (`verify=False`, the ablation the loop logs in its `task_start` event) — so its *self-reported* outcome differs while the external score stays comparable.
- Metrics: verified success rate, agent-reported completions, repeated-run reliability, turns, tokens, cost (mock = $0), cost per verified success (undefined when nothing succeeds), and per-run wall-clock duration (`duration_ms`, harness-side latency).

## Results (actual execution, re-run 2026-12-16 with the third task shape)

| config | runs | pass | rate | reliable | avg turns | tokens |
|---|---|---|---|---|---|---|
| A-minimal | 9 | 6 | 66.7% | 66.7% | 2.33 | 849 |
| B-context | 9 | 6 | 66.7% | 66.7% | 2.33 | 849 |
| C-state | 9 | 6 | 66.7% | 66.7% | 2.33 | 849 |
| D-verify | 9 | 6 | 66.7% | 66.7% | 2.33 | 849 |
| E-combined | 9 | 6 | 66.7% | 66.7% | 2.33 | 849 |

Per task (all configurations identical, by design): honest-write 15/15
verified, patch-apply 15/15 verified, lazy-write 0/15 verified while
15/15 *claimed* — the false-completion detection rate is 100% under
external scoring. Durations: median ≈1.0 ms per run (min 0.086, max 1.9
ms) — mock-model harness latency, recorded per run in `raw.jsonl`.

**Reading.** Verified success is 66.7% for every configuration (one of three task shapes is the intentional liar) because every configuration is scored by the same external criteria — the lazy agent's missing file fails `file_exists` everywhere (H2 confirmed: the claim/verification gap *is* the trap, and it is visible in the raw records: A's lazy runs end at `agent_reported_completion`, D's at `failed_verification`). H1's inflated reporting shows up inside A's own run records — A's harness reports the lazy run as *completed* (no verification applied, `verify=False`), while the external evaluator still refuses to call it a success. That is the naive-100% trap relocated to where it honestly belongs: the harness's self-report, not the scoreboard. H3 confirmed: B/C/E match D on verified outcomes (their subsystems are not stressed by this task mix — see threats).

Cost per verified success is `undefined` for nothing-succeeds cases and `$0.0` for the mock model — never `0.0` when nothing succeeds.

## Threats to validity

1. **Mock model**: scripted behavior, not frontier reasoning — effects are harness-caught, not model-caused. Conclusions transfer to method, not to model rankings.
2. **Task mix (n=3 shapes)**: verification dominates because one task is an intentional liar; the patch-apply task adds a realistic schema but stays synthetic — a real SWE-bench subset needs the hosted model (see NOT RUN). Other mixes would stress compaction, state, policy instead.
3. **n=3 trials**: adequate only because runs are deterministic (identical trials observed); hosted-model extensions need larger n with spread reporting.
4. **Criteria identity**: solved for this run — every configuration is scored by the same external evaluator against the same criteria; variant A's internal `verify=False` ablation affects only its own self-report, never the external score.

## NOT RUN

Hosted-model extension (real LLM): **NOT RUN** — requires paid API credentials. Reproduce: set `HARNESS_ALLOW_NETWORK=1`, `HARNESS_MODEL_BASE_URL`, `HARNESS_MODEL_NAME`; swap `MockModel` for `HostedProvider` in `variants.py`; re-run `run_experiments.py` with larger n.
