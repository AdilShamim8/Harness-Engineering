# Evaluation method — cheatsheet

**Verification (per run):** artifact predicates, never narration.
**Evaluation (per config):** task set × repeated trials, both metric families.

**Sensor order:** types -> tests -> linters -> criteria -> judge -> human.

**Judge hygiene:** calibrate vs frozen human labels; panels reduce variance; report judge version; same-model self-grading is weak.

**Design checklist:** representative set · dev/held-out split · n trials with spread · pinned everything · baseline · success+reliability+cost-per-success+failure taxonomy.

**Formulas:** pass@k = 1 − C(n−c,k)/C(n,k) · cost per success = (spend + failure costs)/successes.
**Red flag:** dev ≫ held-out = overfitting; never re-tune on held-out.
