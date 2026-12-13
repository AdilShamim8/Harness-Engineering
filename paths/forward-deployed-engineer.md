# Forward-deployed engineer path — harnesses in the field

**Who this is for:** You sit between the product and the customer: you deploy, configure, debug and defend AI systems on-site. Companion reading: [FDE-Field-Guide](https://github.com/AdilShamim8/FDE-Field-Guide).

**Time estimate:** ~41 hours over 5–7 weeks.

## The route

| Order | Module | Why FDEs need it | Effort |
| --- | --- | --- | --- |
| 1 | [01 — Fundamentals](../chapters/module-01/README.md) | Diagnosing whether a customer issue is model, harness, or expectations | 3 h |
| 2 | [03 — Specs and context](../chapters/module-03/README.md) | Writing the specs that make deployments succeed; AGENTS.md shaping | 5 h |
| 3 | [04 — Tools, MCP](../chapters/module-04/README.md) | Wiring customer systems into agents safely (adapters, MCP boundaries) | 5 h |
| 4 | [07 — Orchestration](../chapters/module-07/README.md) | Failure routing your on-call pager will thank you for | 5 h |
| 5 | [08 — Security](../chapters/module-08/README.md) | Customer data, approval gates, least privilege in the field | 5 h |
| 6 | [09 — Evaluation](../chapters/module-09/README.md) | Proving to the customer (and your team) that it works | 6 h |
| 7 | [10 — Observability](../chapters/module-10/README.md) | Debugging on-site with traces, not vibes | 4 h |
| 8 | [12 — Economics](../chapters/module-12/README.md) | Per-segment cost per success — the deal economics of agent deployments | 4 h |

## FDE-specific capabilities this builds

1. **Deployment diagnosis in 20 minutes**: trace → taxonomy → layer — is it the model, the harness, or the environment?
2. **Spec-writing as a service**: the difference between a pilot that dazzles and one that delivers is the acceptance criteria you wrote with the customer.
3. **The economics conversation**: pricing a deployment on cost-per-successful-task, not seats.
4. **Escalation design**: approval gates that customers actually use.

## Milestones

- [ ] Ran the debugging-from-trace workflow cold (Module 10 example, no peeking)
- [ ] Designed a customer-facing permission policy (Module 08 interview-prep Q7)
- [ ] Priced a deployment with the Module 12 example's method, with real numbers
- [ ] Completed [Capstone B](../capstones/b-workflow-agent/README.md) — the enterprise workflow shape
