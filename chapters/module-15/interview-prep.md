# Module 15 — interview prep (capstone defense drills)

Provenance: **ORIGINAL PRACTICE QUESTION**. Use the five-part structure (requirement → options → decision+why → cost → flip) for every answer. Full simulated loops are in [interviews/mock-interviews.md](../../interviews/mock-interviews.md).

---

**Q1.** *(AI system design · senior)* "You built the coding-agent capstone. Why a sandboxed workspace per task instead of a shared dev environment?"

**Answer skeleton:** Requirement: parallel tasks with clean, auditable state. Options: shared env + locks / per-task worktree / full container per task. Decision: per-task workspace (per-worktree pattern — documented in the OpenAI essay): conflicts impossible rather than resolved, diffs are audit trails, resets are cheap. Cost: disk/workspace management, warm-up. Flip: heavyweight container isolation when untrusted code execution is in scope (then per-worktree is *inside* the container).
**Rubric:** 3 = options + documented source + honest cost + layered flip; 2 = "worktrees are cleaner"; 1 = "it's safer."

---

**Q2.** *(AI system design · mid)* "Walk me through your workflow agent's failure handling. What happens when the CRM write succeeds but the audit log write fails?"

**Answer skeleton:** Requirement: transactionality across two simulated services. Options: two-phase commit (impossible — external service) / write-ahead audit (audit first, then action, reconcile) / idempotency keys + reconciliation job. Decision: audit-first + idempotency keys — the agent's actions are re-runnable and deduplicated; reconciliation catches drift. Cost: audit-write latency on every action; reconciliation complexity. Flip: if the CRM gains real transactions, move boundary into the service.
**Rubric:** 3 = names the impossibility honestly + idempotent design; 2 = "retry the audit write"; 1 = "transactions."

---

**Q3.** *(behavioral · any level)* "Tell me about a time your agent shipped something wrong."

**Answer skeleton:** The injected failure from your capstone's postmortem: what broke (one sentence), the trace that revealed it, the fix at the right layer, the regression test that now replays the signature, the process change. Demonstrates: observability discipline, root-cause thinking, converting incidents into tests.
**Rubric:** 3 = trace → layer-correct fix → regression test → process; 2 = "we fixed it quickly"; 1 = blame-free waffle.

---

**Q4.** *(AI system design · senior)* "Why does your research-agent capstone refuse to let the agent edit its own task inventory?"

**Answer skeleton:** Requirement: statuses reflect verified truth, not aspiration (Anthropic's documented finding: agents weaken criteria they find inconvenient). Options: trust the agent / free-markdown checklist / guarded JSON with pass-only mutations. Decision: guarded inventory — weakening impossible by construction. Cost: legitimate rework needs a human gate (availability). Flip: versioned criteria service with human-approved diffs at scale.
**Rubric:** 3 = documented finding as decider + guard-as-construction; 2 = "it's safer"; 1 = no mechanism.

---

**Q5.** *(production debugging · senior)* "Interviewer hands you a trace: 30 turns, 28 tool calls, 90k tokens, failure. What do you look at first, second, third?"

**Answer skeleton:** First: the error taxonomy counts and the call-signature dedupe (identical repeats = loop pathology; varied = real exploration). Second: token/cost trajectory per turn (compaction pressure, context explosion). Third: the first anomalous event and the context the model saw that turn. Then classify and name the fix layer. (This is Module 10's workflow — say it in that order.)
**Rubric:** 3 = taxonomy-first, dedupe, trajectory, context-at-failure; 2 = "look for errors"; 1 = "rerun it."

---

**Q6.** *(AI system design · mid)* "How would you extend your capstone from one agent to a team of agents?"

**Answer skeleton:** Requirement: parallelism without lost updates. Options: shared state + locks / ownership assignment + leases/epochs / message-queue pipeline. Decision: ownership (Module 11): assignment-time enforcement, per-agent workspaces, agent-to-agent *review* loops (the documented-success multi-agent pattern) rather than swarms. Cost: coordinator as new failure point (mitigate: epoch bump on restart). Flip: queue infra when durability/throughput demands it.
**Rubric:** 3 = ownership-first + review-loop pattern + coordinator failure story; 2 = "add a queue"; 1 = "agents will coordinate."

---

**Q7.** *(behavioral · any level)* "What's the biggest weakness of what you built?"

**Answer skeleton:** A real one, from your capstone's mandatory "production hardening needed" section: e.g., "sandboxing is workspace-scoped, not OS-level — real untrusted execution needs containers; here's exactly what I'd add and why I didn't (teaching scope, labeled honestly)." Naming a real weakness with its remediation path is the *strongest* available answer; a fake weakness ("I work too hard") is an auto-fail signal.
**Rubric:** 3 = real, specific, with remediation; 2 = vague real weakness; 1 = humblebrag.

---

**Q8.** *(AI system design · senior)* "Design an agent that handles customer support tickets end-to-end. Go."

**Answer skeleton (5 minutes):** Triage the trust model first (untrusted tier: tickets; tools: read CRM, draft reply, issue refund ≤ $X with approval). Loop with budgets; verification: reply criteria (facts correct against CRM, tone, no commitments beyond policy) + deterministic checks (order number exists). Governance: approval gates for irreversible/money actions, audit everything, escalation path. Evaluation: task set with dev/held-out, judges for tone + deterministic fact checks, cost per successful ticket. State: session handoff when tickets take days. Close with trade-offs and what you'd build first (MVP: read + draft + human send).
**Rubric:** 3 = trust model first + verification + economics + MVP cut; 2 = feature list with tools; 1 = "connect an LLM to the helpdesk."
