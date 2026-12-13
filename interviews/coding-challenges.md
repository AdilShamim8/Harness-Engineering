# Coding challenges — 25 runnable problems

Provenance: **ORIGINAL PRACTICE QUESTION** for all. Each challenge states the problem and acceptance criteria; reference solutions in [solutions/challenge_solutions.py](solutions/challenge_solutions.py); executable tests in [test_challenges.py](test_challenges.py).

Run: `pytest interviews/test_challenges.py` (offline, deterministic, standard library only).

Difficulty: E/M/H. Modules map to the course.

| # | Challenge | Topic | Difficulty | Module |
| --- | --- | --- | --- | --- |
| 1 | minimal_loop | run a scripted model+tools to a final answer | E | 02 |
| 2 | turn_budget | stop after N turns with a named status | E | 02 |
| 3 | unknown_tool_observation | unknown tool → error observation, no crash | E | 02 |
| 4 | loop_detector | identical (name,args) beyond threshold | E | 02 |
| 5 | schema_validation | typed validation, actionable messages | E | 04 |
| 6 | unknown_param_rejection | list allowed parameters on unknowns | M | 04 |
| 7 | result_normalization | non-serializable → string, never crash | E | 04 |
| 8 | deny_by_default | no matching rule → deny with reason | E | 08 |
| 9 | argument_constraint | writes allowed only under reports/ | M | 08 |
| 10 | enforce_ask | 'ask' verdict routes to an approver | M | 08 |
| 11 | bracket_untrusted | untrusted inputs marked as data | E | 03 |
| 12 | region_truncation | oversized tool result cut with marker | M | 03 |
| 13 | compact_with_ledger | summary keeps the action ledger | H | 03 |
| 14 | checkpoint_roundtrip | save/restore context + pending steps | M | 05 |
| 15 | inventory_guard | passed is final; pass-only updates | M | 13 |
| 16 | traverse_block | ../, absolute paths, empty names rejected | E | 06 |
| 17 | idempotency_key | at-most-once execution per key | M | 07 |
| 18 | retry_classification | 429/timeout transient; ValueError permanent | E | 07 |
| 19 | topological_order | dependency order; cycles raise | M | 07 |
| 20 | failure_routing | critical step aborts; dependents blocked | H | 07 |
| 21 | artifact_criteria | file-existence catches the liar | E | 09 |
| 22 | judge_panel_vote | majority vote across three judges | M | 09 |
| 23 | cost_per_success | spend + human term per success | M | 12 |
| 24 | lease_epoch | stale-epoch claim rejected after restart | H | 11 |
| 25 | replay_signature | failure signature + regression guard | H | 10/15 |

## Example statement (challenge 9)

> `write_allowed(policy_path, arguments)` — a rule allows `write_file` **only** when `path` starts with `reports/`. Implement the check so `("write_file", {"path": "reports/q3.md"})` is allowed, `("write_file", {"path": "etc/passwd"})` is denied (constraint failed), and any unlisted tool is denied by default. Return `(verdict, reason)`.

Full statements live in the docstrings of the reference solutions (open them only after attempting each problem), and the tests define the acceptance criteria precisely — test-first, like production.
