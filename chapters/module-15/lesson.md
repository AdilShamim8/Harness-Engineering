# Lesson — Production capstones and career preparation

## 1. A practical problem

You have just been told the interview loop for an agent-infrastructure role: one systems-design round ("design a reliable coding agent for internal use"), one practical round ("debug this failing agent from its trace"), one behavioral round ("tell me about a time your agent shipped something wrong"). Nothing in your résumé says *I have built this*. Reading fourteen modules does not close that gap. Building and defending one complete harness does — and this module is where you do it.

## 2. Learning objectives and prerequisites

See the [module README](README.md). All prior modules are prerequisites — the capstones integrate every one of them.

## 3. Predict before you read

> **Prediction:** Which capstone will interviewers find most impressive: (a) the one with the most features, (b) the one with the cleanest threat model and evaluation, (c) the one that handles the most exotic edge cases? Write your answer; check §4.3.

## 4. First-principles explanation

### 4.1 The three capstones

All three ship as runnable, tested projects built on MiniHarness — each with an architecture document, a threat model, an evaluation methodology, failure scenarios and a "what production hardening would still be needed" section (that section is mandatory: claiming production-readiness without evidence is forbidden by this repository's own standards).

**Capstone A — Reliable coding agent** ([capstones/a-coding-agent](../../capstones/a-coding-agent/README.md)). Accepts a task, works in a restricted repository workspace, proposes file changes, runs tests, verifies completion, produces an auditable report. Exercises: sandboxing (06), typed tools (04), verification (09), permissions (08), traces (10). The SWE-agent shape.

**Capstone B — Enterprise workflow agent** ([capstones/b-workflow-agent](../../capstones/b-workflow-agent/README.md)). Interacts with a simulated CRM/support environment (clearly labeled simulation) through validated tools: approval gates, transaction boundaries, idempotency keys, persistent state, business-rule verification. Exercises: orchestration (07), state (05), economics (12), governance (08). The τ²-Bench shape.

**Capstone C — Long-running research agent** ([capstones/c-research-agent](../../capstones/c-research-agent/README.md)). Works on permitted research tasks across multiple sessions: collects sources, persists progress, resumes after interruption, produces a verified report. Exercises: the initializer pattern (13), inventory (05), handoffs (11), evidence discipline (09). The Anthropic long-running pattern — and the shape of this very repository.

### 4.2 The defense: how to talk about what you built

The interview-grade structure for any decision you made:

1. **The requirement** — what the system needed, in one sentence.
2. **The options** — the 2–3 real alternatives (from the module trade-off tables).
3. **The decision and why** — the constraint that decided it, with evidence (a measurement, a source, a failure you observed).
4. **The cost** — what you gave up, said out loud.
5. **The re-decision trigger** — what change would flip it.

That last two are what separate senior answers: almost nobody volunteers costs and flip conditions. The trade-off tables in modules 02–14 are your study material — every row is an interview answer skeleton.

### 4.3 The §3 answer

**(b) threat model + evaluation depth** impresses most — because it is hardest to fake. Features (a) read as scope-creep; exotic edge cases (c) read as trivia. A clean threat model and an honest evaluation demonstrate exactly the judgment agent-infrastructure teams are hiring: what can go wrong, how you know it works, and where you don't know. This is why every capstone *requires* those sections, and why the interview bank drills them.

### 4.4 The portfolio path

Your capstone becomes evidence: public repo, clean README (30-second promise), architecture doc, threat model, test suite green in CI, an experiments folder with real executed results, a written postmortem of one failure you injected and fixed. Interviewers can *run your thing* — that beats any bullet point. The mock interviews in [interviews/](../../interviews/) simulate the loop; the flashcards keep the vocabulary sharp.

## 5. Architecture diagram

The integrated capstone stack — every subsystem from the course in one graph:

```mermaid
flowchart TD
    SPEC[task spec + criteria] --> LOOP[agent loop 02]
    LOOP --> CTX[context manager 03]
    LOOP --> TOOLS[typed tools 04]
    TOOLS --> PERM[permissions 08]
    PERM --> SBX[sandbox 06]
    LOOP --> STATE[state + checkpoints 05]
    STATE --> INV[task inventory 13]
    LOOP --> VER[verification 09]
    LOOP --> EVT[event log 10]
    EVT --> REP[replay + diff 10]
    EVT --> EVAL[evaluation runner 14]
    EVAL --> COST[cost per success 12]
    STATE --> MULTI[handoffs 11]
    VER --> AUDIT[auditable report]
```

## 6. Minimal runnable example

`examples/run_example.py` is the one-file integration: a spec → loop → tools → permissions → verification → trace → guarded inventory, in ~80 lines of driver code using only MiniHarness components you have already met. Read it as the capstone skeleton; each capstone expands one region of the graph above.

```bash
python chapters/module-15/examples/run_example.py
```

## 7. Realistic industry application

All three capstones mirror real products: A ≈ SWE-agent/Codex-class coding agents; B ≈ enterprise tool-use agents (the τ²-Bench world); C ≈ Anthropic's long-running pattern and every research-agent product. The defense skills (§4.2) are the same in every agent-infrastructure interview loop — see [interviews/mock-interviews.md](../../interviews/mock-interviews.md) for complete simulated sessions.

## 8. Failure scenario (watch it happen)

**The unexplainable success:** your capstone passes all its tests, and in the interview you are asked "why did you use a JSON inventory instead of a database?" — and you say "it was in the module." That answer fails you. The fix is the defense structure (§4.2): the *requirement* was agent-proof guarded state; the *options* were markdown/JSON/DB; the *decider* was the documented finding that models rewrite markdown and the guards need only rules, not an engine; the *cost* is queryability at scale; the *flip* is concurrent multi-agent writers needing transactions. Know your own repo's decisions as decisions — every ADR in [docs/DECISIONS.md](../../docs/DECISIONS.md) is formatted exactly this way.

## 9. Debugging and recovery exercise

Interviewer: "Your coding agent passed the tests but reverted a security fix. Walk me through your harness's failure and the fix." Draft the answer using the five-part structure before expanding.

<details><summary>One strong answer shape</summary>

Requirement: verify fixes without letting the agent weaken criteria. Options: trust the model's claim / run tests as the agent leaves them / check criteria against artifacts with guarded test-list immutability. Decision: artifact criteria + the Anthropic guard rule (the model may not edit the test inventory) — because premature victory is a documented failure mode, not a hypothesis. Cost: an agent that legitimately must delete a test needs a human gate (availability cost). Flip: if criterion maintenance at scale becomes the bottleneck, move to a versioned criteria service with human-approved diffs. Then: the incident process — trace shows the revert, verification caught it or didn't (if it didn't, the criteria missed "security-relevant files unchanged" — add it), regression test replays the signature.
</details>

## 10. Trade-offs and alternatives

| Decision | Upside | Cost |
| --- | --- | --- |
| One deep capstone | Real mastery of one shape; best interview depth | Narrower coverage |
| Three shallow capstones | Breadth across shapes | Nothing defensible deeply |
| Capstone on MiniHarness | Integrable, tested, offline; docs exist | Constrains the stack (by design) |
| Capstone on a framework | Production-ish ergonomics | You learn the framework, not the harness; can't defend internals |
| Portfolio with executed experiments | Credibility few candidates have | Time (this repo's method makes it cheap) |

## 11. Security considerations

The capstones' mandatory sections *are* the security work: threat model, least-privilege policy, sandbox boundary honesty, guarded criteria, secrets hygiene, audit trail. Reminder for the portfolio: redact anything sensitive, pin dependencies, and never demo with real credentials.

## 12. Common mistakes

1. Building features before the evaluation exists (unmeasurable from day one).
2. Claiming production readiness — the standard here is *documented* hardening gaps.
3. Skipping the threat model because "it's a demo."
4. Interview answers as feature lists instead of decisions-with-costs.
5. No failure postmortem — the artifact interviewers trust most is the one showing what you broke and fixed.
6. Letting the capstone rot after the interview: it's a living portfolio piece.

## 13. Interview questions

[interview-prep.md](interview-prep.md) — capstone-defense drills; full loops in [interviews/mock-interviews.md](../../interviews/mock-interviews.md).

## 14. Active recall and practice quiz

[quiz.md](quiz.md).

## 15. References

The capstones: [A](../../capstones/a-coding-agent/README.md) · [B](../../capstones/b-workflow-agent/README.md) · [C](../../capstones/c-research-agent/README.md). Decision records: [docs/DECISIONS.md](../../docs/DECISIONS.md). Interview pathways: [interviews/README.md](../../interviews/README.md).

## 16. Completion criteria

- [ ] Completed at least one capstone with all mandatory sections (architecture, threat model, evaluation, failures, hardening gaps)
- [ ] Ran its full test suite green from a clean checkout
- [ ] Defended three design decisions using the five-part structure (record yourself)
- [ ] Completed one mock interview loop without notes
- [ ] Scored ≥ 8/10 on the quiz
