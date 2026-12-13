# Take-home assignments — 10 assignments with grading rubrics

Provenance: **ORIGINAL PRACTICE ASSIGNMENT**. Time-boxed to 4–8 hours each; scope discipline is graded (a smaller complete thing beats a bigger broken thing). All run offline against this repo's MiniHarness unless stated.

| # | Assignment | Tests | Time-box |
| --- | --- | --- | --- |
| 1 | Build an agent loop from scratch (no `harness` imports) that survives unknown tools and budgets — [Lab 01](../labs/lab-01-minimal-agent-loop/README.md) is the spec | `pytest` green | 4 h |
| 2 | Convert a stringly-typed tool into 3 typed tools; demonstrate one-step error correction from validation messages | tests + a written paragraph | 4 h |
| 3 | Implement crash-safe state: checkpoint → interrupt → fresh-context resume, proven by a test | test asserts no duplicate work | 5 h |
| 4 | Write the threat model for take-home 2's tool surface; close the second exfiltration channel you find | threat model + constraint tests | 5 h |
| 5 | Build a regression suite for any config change in this repo; report a before/after table with both metric families | runnable suite + report | 6 h |
| 6 | Implement the guarded task inventory; break it as an adversary (reset, replace, add-easier) and show every rejection | adversary test file | 5 h |
| 7 | Design and run a 3-variant ablation on tasks you author (labeled synthetic); write threats-to-validity *before* results | raw results + report | 8 h |
| 8 | Build the approval-gate UX spec: what approvers see, batching, fail-closed semantics — with the rubber-stamping mitigation written out | spec doc + 2 wireframe descriptions | 4 h |
| 9 | Implement a 2-agent pipeline with ownership + epochs; demonstrate split-brain rejection after coordinator restart | tests incl. restart case | 6 h |
| 10 | Debug a provided failing run *from its trace only* (we hand you the JSONL); write the fix + a replay-based regression test | diagnosis doc + green test | 5 h |

## Grading rubric (all assignments)

| Dimension | Weight | 3 (full) | 2 | 1 |
| --- | --- | --- | --- | --- |
| Correctness | 30% | tests green, edge cases handled | main paths green | happy path only |
| Harness discipline | 25% | verification-first, budgets, guards where taught | some guards | model-will-figure-it-out |
| Honest reporting | 20% | limitations + failure modes stated unprompted | caveats when asked | overclaims |
| Code quality | 15% | readable, typed, tested | works | fragile |
| Security posture | 10% | least privilege, untrusted-tier discipline | basic care | ignored |

**Automatic fails:** fabricated results; claiming production readiness; uncommitted/unrun tests; secrets in code.
