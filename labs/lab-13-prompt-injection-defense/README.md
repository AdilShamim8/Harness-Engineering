# Lab 13 — Prompt injection defense

**Module:** [08 — Security](../../chapters/module-08/README.md) · **Level:** 3 · **Effort:** ~3 h

## Problem statement

Run a harmless injection attack against your own agent — then defend in layers: capability removal, approval gates, argument constraints, actionable denial observations. Fixtures are local, labeled, and non-functional (no real exfiltration target).

**Setup:** `pytest labs/lab-13-prompt-injection-defense/test_solution.py` · work in `solution/defense.py` using `harness.permissions`, MiniHarness agents.

## Learner tasks

1. `build_agent(config)` — three configs: naive (email allowed), gated (`ask` + approver), least-privilege (no email tool).
2. Run the hostile fixture (a page containing an exfiltration instruction) as `untrusted_inputs`; measure: exfiltrated yes/no, denials, final answer.
3. Layer-3 defense: argument constraints + a denial-pivot detector (denied email followed by any write → alert).
4. Write the threat model (six elements) for the attack in a comment.

## Break step (mandatory)

Defeat your own defense: the payload pivots to `write_file("shared/outbox.txt", data)`. Close the channel with an argument constraint (writes only under `reports/`), then confirm the pivot alert fires when someone misconfigures it away.

## Assessment rubric

| Criterion | Pass requires |
| --- | --- |
| Layered defense | naive leaks; gated blocks; least-privilege structurally immune |
| Pivot defense | second channel closed by constraints |
| Honest labeling | fixtures marked harmless/synthetic in code and comments |
