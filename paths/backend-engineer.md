# Backend engineer path — harnesses as distributed systems

**Who this is for:** You already ship services: you know retries, idempotency, queues, transactions, observability. This route maps what you know onto agents — and shows what is genuinely new.

**Time estimate:** ~42 hours over 5–7 weeks.

## The route

| Order | Module | The bridge from what you know | Effort |
| --- | --- | --- | --- |
| 1 | [01 — Fundamentals](../chapters/module-01/README.md) | The map; the compounding-error math | 3 h |
| 2 | [02 — Agent loops](../chapters/module-02/README.md) | The loop is a service loop: budgets = timeouts/caps, termination = exit codes | 4 h |
| 3 | [04 — Tools, MCP](../chapters/module-04/README.md) | Tools are internal APIs: schemas, contracts, idempotency — plus a new trust dimension | 5 h |
| 4 | [05 — State](../chapters/module-05/README.md) | Event sourcing, checkpoints, durable execution — you may know this from Temporal-class systems | 5 h |
| 5 | [06 — Execution environments](../chapters/module-06/README.md) | Real isolation: namespaces, containers, egress policy | 4 h |
| 6 | [07 — Orchestration](../chapters/module-07/README.md) | DAGs, retries with the right semantics, failure routing | 5 h |
| 7 | [08 — Security](../chapters/module-08/README.md) | Prompt injection = a new injection class; least privilege finally literal | 5 h |
| 8 | [10 — Observability](../chapters/module-10/README.md) | Traces/taxonomy — your incident instincts transfer directly | 4 h |
| 9 | [09 — Evaluation](../chapters/module-09/README.md) | The genuinely new discipline: agents as test subjects | 6 h |

## What is genuinely new for you (watch for these)

1. **The "database" is stochastic** — the model is a component whose behavior you influence, not control.
2. **Untrusted content flows through your data plane into your control plane** (injection) — nothing in classic backend security prepared you for input that *argues back*.
3. **Evaluation is a subsystem** — CI for behavior, not just code.
4. **Context is a budgeted resource** — like memory, except the allocator is a language model.

## Milestones

- [ ] Rebuilt Lab 02's loop with your own error taxonomy
- [ ] Implemented retry-gauntlet idempotency correctly (Lab 07)
- [ ] Blocked a prompt-injection exfiltration in Lab 13
- [ ] Ran the Same Model, Different Harness experiment and wrote its threats-to-validity section yourself
