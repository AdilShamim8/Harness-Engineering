# Module 13 — interview prep

Provenance: **ORIGINAL PRACTICE QUESTION** unless noted.

---

**Q1.** *(long-running agents · senior · hard)* "Design the workflow for an agent that builds a product over a week of daily sessions."

**Expected answer:** Initializer session delivers init.sh (setup + smoke test), guarded JSON inventory (all failing), progress record, first commit. Daily sessions: ground truth first (git log, progress), pick ONE item, smoke test before work, implement + verify against the criterion, guarded status update (false→true only), progress note with commit hash, clean state at session end. Done = inventory 100% + clean-checkout suite green. Mention the three failure modes the design counters (one-shotting, premature victory, untested completions).

**Rubric:** 3 = all initializer artifacts + routine + guarded updates + clean-checkout done; 2 = "save state and resume"; 1 = "use a bigger context window."
**Follow-up:** "Session 2 leaves main broken. Where does your design catch it?" (Smoke test at session 3 start + clean-checkout acceptance.)

---

**Q2.** *(long-running agents · mid · medium)* "Why a guarded JSON inventory instead of a markdown checklist the agent maintains?"

<details>
<summary>Expected answer</summary>
Robustness against the agent itself: markdown is prose — the model rewrites it naturally, "clarifying" items into done, deleting inconvenient tests. JSON with guarded mutations (statuses false→true only via verification code the agent can't edit) makes weakening impossible by construction. Observed in the wild: models rarely inappropriately overwrite JSON, and freely rewrite markdown.
</details>

**Rubric:** 3 = guard rules as construction + the rewrite failure mode; 2 = "JSON is structured"; 1 = "databases are enterprise."

---

**Q3.** *(long-running agents · mid · easy)* "What does 'clean state' mean at session end, and why is it a rule?"

<details>
<summary>Expected answer</summary>
Mergeable to main: no major bugs, orderly docs, meaningful diff. It is a rule because the next session starts from the repo, not from memory — every violation is inherited as undocumented half-work, the one-shotting failure passed forward.
</details>

**Rubric:** 3 = mergeable definition + inheritance argument; 2 = "commit your work"; 1 = "clean code."

---

**Q4.** *(long-running agents · senior · medium)* "Compare Anthropic's session-choreography pattern with OpenAI's long-single-session build. When does each win?"

**Expected answer:** Anthropic: initializer + one-item sessions + guarded inventory — wins when sessions are short/unstable (context ceilings, crashes, human checkpoints) and when handoffs must be auditable; each session is cheap to lose. OpenAI: long single sessions with re-grounding apparatus (per-worktree apps, ephemeral observability, teaching linters, GC agents) — wins when deep context continuity matters and the harness investment exists. Both share: verify-before-accept, structured state, clean restarts. Choose on session-length economics and harness maturity.

**Rubric:** 3 = both patterns' mechanisms + shared principles + selection criteria; 2 = "both work"; 1 = name-drops only.

---

**Q5.** *(long-running agents · junior · easy)* "Why does every session start by running the smoke test before doing any work?"

<details>
<summary>Expected answer</summary>
To catch inherited breakage before attributing it to (or building on top of) the new session's work. Without it, session N debugs session N−1's bugs believing they are its own, or worse, verifies its feature against a broken base.
</details>

**Rubric:** 3 = inherited-breakage framing + the false-verification consequence; 2 = "check it works"; 1 = "good practice."

---

**Q6.** *(long-running agents · mid · medium)* [DERIVED FROM PUBLIC JOB REQUIREMENTS] "The agent must run for days. What breaks first, and what do you build?"

**Expected answer:** First: the context window and state continuity (one-shotting), then verification discipline (premature victory), then reproducibility (environment drift). Build in order: durable structured inventory, session routine with checkpoints, verification engine over artifacts, resumability (checkpoint before risky ops), and budget-driven termination (Module 02). The honest note: the *model* is rarely what breaks — the state choreography is.

**Rubric:** 3 = ordered failure prediction + matching build list; 2 = "add checkpoints"; 1 = "use a better model."

---

**Q7.** *(long-running agents · senior · hard)* "Your multi-day agent keeps drifting back to already-finished features and re-doing them. Diagnose."

**Expected answer:** The inventory's statuses are not reaching the decision path: either sessions don't read the board first (routine step 1), or the model doesn't trust/see statuses (context assembly doesn't include the board), or the guard rules prevent updates so nothing ever gets marked (statuses stuck at todo → eternal redo). Fixes: board is mandatory session-start context; statuses update via verification only (so they're trustworthy and thus followed); dedupe completed work at planning time (executor consults inventory); progress notes must include commit hashes making redone work visible in the log.

**Rubric:** 3 = three-branch diagnosis + fixes at each layer; 2 = "tell it to check the list"; 1 = "it forgets."

---

**Q8.** *(security · senior · medium)* "Long-running state as attack surface — walk the threats."

**Expected answer:** The inventory is a trust boundary (only verification code sets statuses — else injection flips criteria); progress files influence future sessions but record claims, not truth (never drive privileged decisions from them); init.sh executes repo content (pin, verify, sandbox); inherited workspaces/envs are persistent attack surface (validate what you didn't build). Framing: every cross-session artifact is both memory and injection vector; guard both directions.

**Rubric:** 3 = four-vector threat walk + guard mechanisms; 2 = "sanitize inputs"; 1 = "agents are risky."
