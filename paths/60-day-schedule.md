# 60-day schedule — core engineering build-out

**Scope:** Level 2 complete + security fundamentals. ~70 hours total (assumes the [30-day](30-day-schedule.md) foundations or equivalent). Continue along your chosen [path](README.md).

## Weeks 5–6 — execution environments and orchestration

| Day | Work | Hours |
| --- | --- | --- |
| 29–30 | [M06 lesson](../chapters/module-06/lesson.md) + example + quiz | 3 |
| 31–32 | [Lab 06 — safe file editing](../labs/lab-06-safe-file-editing/README.md) | 3.5 |
| 33–34 | [M07 lesson](../chapters/module-07/lesson.md) + example + quiz | 3 |
| 35–36 | [Lab 07 — retry and timeout recovery](../labs/lab-07-retry-timeout-recovery/README.md) | 4 |
| 37 | Write a plan (DAG + criticality) for a real recurring task you perform | 1.5 |

## Weeks 7–8 — security

| Day | Work | Hours |
| --- | --- | --- |
| 38–39 | [M08 lesson](../chapters/module-08/lesson.md) — read twice; it is dense | 4 |
| 40 | Module example: watch the three defenses | 1 |
| 41–43 | [Lab 13 — prompt injection defense](../labs/lab-13-prompt-injection-defense/README.md) | 5 |
| 44 | Threat-model one system you actually use (the six elements) | 1.5 |
| 45–49 | Consolidation: flashcards L2; redo any quiz < 8/10; run the M15 integration example again and explain the permission gate | 4 |

## Weeks 9–10 — verification and a mini-ablation

| Day | Work | Hours |
| --- | --- | --- |
| 50–51 | [M09 lesson](../chapters/module-09/lesson.md) + example + quiz | 3.5 |
| 52–53 | [Lab 09 — deterministic verification](../labs/lab-09-deterministic-verification/README.md) | 3.5 |
| 54–55 | [M14 lesson](../chapters/module-14/lesson.md) + run the miniature ablation | 3.5 |
| 56–58 | Run the [Same Model, Different Harness](../experiments/) suite; read the report; write its threats-to-validity in your own words | 4 |
| 59–60 | Checkpoint: build a tiny agent end-to-end (spec → loop → tools → policy → verification) without copying | 4 |

## Exit criteria

- [ ] Explained why a subprocess is not a sandbox — and what is
- [ ] Implemented retry gauntlet idempotency and defended the semantics
- [ ] Blocked an injection attack in layers and closed the second exfiltration channel
- [ ] Ran a controlled experiment and wrote its threats section

Next: the [90-day schedule](90-day-schedule.md) — production engineering and a capstone.
