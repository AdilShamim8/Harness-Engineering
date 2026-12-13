# Mock interviews — 10 complete sessions

Provenance: **ORIGINAL PRACTICE SESSIONS** written for this course. Format per session: the three questions with what a strong answer contains, the follow-up that separates levels, and the trap to avoid. Practice out loud; record yourself; time each session to 45 minutes.

## Sessions 1–3: junior loop (fundamentals + one build)

**Session 1 — Foundations.**
Q1: "Define model, agent, harness — and why do strong models still fail on real tasks?" (compounding math + the five subsystems). Q2: "Walk through one agent turn with its guards." Q3: "Your agent claims a file is written that isn't. Which subsystem failed and what's the fix?"
Follow-up separator: "What would you add FIRST if you could add one mechanism?" (Verification — cheapest, highest leverage.)
Trap: answering Q3 with "better prompting."

**Session 2 — Build walk-through.**
Bring Lab 01. Q1: "Explain your loop's termination states." Q2: "Show me the event trace of your break step." Q3: "What did the duplicate-call guard teach you that the happy path didn't?"
Separator: volunteering what your implementation *doesn't* handle.
Trap: reading your code as the answer.

**Session 3 — Debugging basics.**
Q1: "A run failed with budget exhaustion. Diagnosis workflow?" (Trace → taxonomy → first anomaly → context-as-seen.) Q2: "The same tool call appears 6 times. What's wrong and who fixes it — model or harness?" Q3: "When is an error an observation, not an exception?"
Separator: naming the failure classes before hypothesizing.
Trap: jumping to "rerun it."

## Sessions 4–7: mid-level loop (design + trade-offs)

**Session 4 — Tools and context design.**
Q1: "Design the tool interface for [GitHub issues / your domain]." Q2: "AGENTS.md: 100 lines or 1,000?" Q3: "Compaction dropped the ledger and the agent repeats calls — diagnose and fix."
Separator: option lists with deciders, not preferences.
Trap: one generic `run(command)` tool.

**Session 5 — Security.**
Q1: "Threat-model a web-summarizing agent with email access." Q2: "The email gate holds; the payload pivots to write_file. Close it." Q3: "Fail-open or fail-closed for three scenarios I name."
Separator: capability removal before gates.
Trap: "the model can tell it's an injection."

**Session 6 — Evaluation.**
Q1: "Design the regression suite for our agent; what runs in CI?" Q2: "Judge panel disagrees with humans on long answers. Diagnose." Q3: "Dev 100%, held-out 61%. What now?"
Separator: both metric families everywhere; "no significant difference" said out loud.
Trap: tuning on held-out "just once."

**Session 7 — Orchestration.**
Q1: "Design the weekly-report workflow with failure routing." Q2: "A non-idempotent payment got retried. Everything that was wrong." Q3: "When is a model planner worth its costs?"
Separator: failure routing as policy (abort/skip/escalate), not vibes.
Trap: retrying non-idempotent tools "carefully."

## Sessions 8–10: senior loop (architecture + judgment)

**Session 8 — Fleet platform.**
Q1: "Design the platform for 10,000 concurrent agent sessions." Q2: "A tenant's agent hammers a customer API — containment at which layer?" Q3: "What observability questions must your event lake answer, and what do you NOT store?"
Separator: blast-radius thinking; cost as a first-class signal.
Trap: monitoring without taxonomy.

**Session 9 — Long-running + research judgment.**
Q1: "Design day-scale research automation with crash recovery." Q2: "Your E-config scores below D in an ablation. Interpret." Q3: "What would you NOT automate, even with perfect models?"
Separator: honest interpretation of 'worse' results (interaction effects, task-mix).
Trap: explaining away a result instead of investigating it.

**Session 10 — Behavioral + capstone defense.**
Q1: "Tell me about a time your agent shipped something wrong." (trace → fix → regression test → process change). Q2: "Defend your capstone's biggest decision with costs and flip conditions." Q3: "What's the biggest weakness of what you built?"
Separator: a REAL weakness with a remediation path.
Trap: humblebrags; "I work too hard."

---

**Practice protocol.** One session per day max; alternate speaking and writing answers; score yourself against the separators (3 = said it unprompted, 2 = said it when asked, 1 = missed it); re-drill any session scoring under 2 after 48 hours.
