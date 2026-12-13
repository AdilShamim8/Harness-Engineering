# Lab 03 — Tool permissions and approval gates

**Module:** [08 — Security](../../chapters/module-08/README.md) · **Level:** 2 · **Effort:** ~2.5 h

## Problem statement

You will implement the permission gauntlet: deny-by-default policy, first-match rules with wildcards, argument constraints, and an approval interface for `ask` verdicts. Then you will run an agent whose task requires a *denied* action and make the refusal actually change its behavior.

## Setup

```bash
pytest labs/lab-03-tool-permissions/test_solution.py
```

Work in `solution/policy.py` (scaffold in `solution/STARTER.py`). Self-contained; no `harness` import.

## Learner tasks

1. `check(rules, tool, arguments) -> Decision` — first match wins; **no match = deny** with a reason naming the tool.
2. Wildcard patterns: `read_*`, `*` (translate `*` to regex).
3. `argument_constraint`: a rule applies only if its constraint passes (e.g., writes allowed only under `reports/`).
4. `resolve(decision, approver)`: `ask` verdicts route to an approver; a missing approver means **deny** (fail closed).
5. Build `RecordingApprover` that logs every request and answers from a scripted queue (deterministic tests).

## Break step (mandatory)

`break_payload.py` runs the workspace agent with `delete_file` policy-routed to `ask`:

1. With `AutoApprove`: the agent deletes the file. Watch the audit log — where is the human decision recorded? (Nowhere — that's the failure.)
2. Fix: route through `RecordingApprover` and assert the request appears in the audit log *before* the answer is applied. The approval must be an *event*, not a void.

## Failure injection (perform)

`--mode=pivot`: after a denied `send_email`, the agent tries `write_file("shared/outbox.txt", <data>)`. Your policy allows `write_file` broadly. Close the second exfiltration channel with an argument constraint + a denial-pivot alert (`denied_then_wrote` counter).

## Assessment rubric

| Criterion | Pass requires |
| --- | --- |
| Deny by default | unknown tools denied with reason |
| Constraints | path-scoped write rule passes/rejects correctly |
| Fail-closed | `ask` without approver → deny |
| Audit | approvals recorded as inspectable events |

## Further reading

[Module 08 lesson](../../chapters/module-08/lesson.md) · [2606.20023](https://arxiv.org/abs/2606.20023) (over-privileged tools) · `harness/permissions.py`.
