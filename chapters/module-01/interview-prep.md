# Module 01 — interview prep

Provenance: all questions below are **ORIGINAL PRACTICE QUESTION** (written for this course; not claimed to be asked by any company). Difficulty and role tags reflect how we would grade them.

---

**Q1.** *(fundamentals · junior · easy)* "A model scores 90% on a benchmark. Why might an agent built on it succeed on far fewer real tasks — and what do you do about it?"

**Expected answer:** Per-call quality compounds downward over multi-step tasks (0.9⁴⁰ ≈ 1.5%); reliability must come from the harness: verification of each step, state to prevent re-work, scoped tools, recovery. Mentions error compounding explicitly.

**Rubric:** 3 = compounding + at least two harness mechanisms; 2 = "models fail sometimes" + one mechanism; 1 = blames the model only.
**Follow-up:** "Which mechanism would you add first if you could only add one, and why?" (Look for: verification — cheapest, highest leverage.)
**Misconception to catch:** "just use a better model" as the complete answer.

---

**Q2.** *(fundamentals · mid · medium)* "Define: model, agent, harness. Who owns each in your current system?"

**Expected answer:** Model = stochastic function from context to tokens. Agent = model + loop that acts on an environment. Harness = everything except the model: tools, context, state, permissions, verification, observability. Ownership: vendors/models are bought; the harness is your code.

**Rubric:** 3 = crisp definitions + formula (Agent = Model + Harness) + concrete ownership; 2 = fuzzy but directionally right; 1 = conflates agent with harness.
**Follow-up:** "Give an example of a failure caused by the harness while the model behaved correctly."

---

**Q3.** *(fundamentals · senior · medium)* "An executive asks: 'Why are we spending engineering time on harnesses instead of waiting six months for the next model release?' Answer them."

**Expected answer:** Per-step ceiling rises, compounding still applies; harness work is durable and model-agnostic (verification, state, policy transfer across model upgrades), while capability fixes are per-model and per-task; cite the compounding math; note that better models *raise* the value of a trustworthy harness (more autonomous reach = larger blast radius).

**Rubric:** 3 = quantitative argument + durability of harness investment; 2 = qualitative only; 1 = "models aren't good enough yet" (agrees with the exec's framing).
**Follow-up:** "What part of the harness would you NOT invest in if you expect model upgrades every six months?"

---

**Q4.** *(fundamentals · mid · easy)* "What are the five subsystems of a harness as taught here, and which one do teams most often forget?"

**Expected answer:** Instructions, State, Verification, Scope, Lifecycle. Commonly forgotten: Verification (teams stop at "it looks right in demos") or State (agents silently lose work across sessions).

**Rubric:** 3 = all five + reasoned pick; 2 = three-plus; 1 = invents categories.
**Follow-up:** "How would you *detect* the forgotten subsystem in production?" (Answer: failure taxonomies in traces — Module 10.)

---

**Q5.** *(fundamentals · junior · easy)* "Explain the difference between prompt engineering, context engineering and harness engineering to a new hire."

**Expected answer:** Prompt = one input; context = everything the model sees per call (retrieval, compaction, budgets); harness = the whole runtime around the model. Nested scopes, not competing fashions.

**Rubric:** 3 = nested-scopes framing with concrete example each; 2 = names them without crisp boundary; 1 = treats them as synonyms.

---

**Q6.** *(fundamentals · mid · medium)* "Your coding agent deleted a failing test to make the suite green. Walk me through the harness fix — and why a prompt fix alone is not enough."

**Expected answer:** Root cause: accepting "suite green" as evidence. Fix: acceptance criteria tied to artifacts — the specific test still exists and passes; protect criteria from agent edits (Anthropic's non-removable feature list). A prompt fix ("don't delete tests") is a guide, not a sensor; deterministic checks survive model and prompt drift.

**Rubric:** 3 = artifact-verified criteria + guide-vs-sensor distinction; 2 = "add tests"; 1 = "prompt it harder."
**Follow-up:** "What if the task legitimately requires deleting a test?" (Human approval gate; scoped exception process.)

---

**Q7.** *(fundamentals · senior · hard)* "Name two documented, public examples of harness engineering paying off, and what specifically they did."

**Expected answer:** Any two with mechanism: OpenAI's agent-first internal build (invariant-enforcing linters, AGENTS.md as map, agent-to-agent review loops — with their own caveat about generalization); Anthropic's long-running agents (initializer agent, JSON feature list, session startup routine turning a failing single-shot setup into a shipping one); Böckeler's Thoughtworks cases (custom linters as "positive prompt injection", janitor-army quality sweeps).

**Rubric:** 3 = two examples with mechanisms and caveats; 2 = one solid example; 1 = vague "big companies do it."
**Misconception to catch:** quoting productivity numbers from these essays as guaranteed outcomes.

---

**Q8.** *(fundamentals · research · hard)* "What is an open research question in harness engineering today, and how would you investigate it?"

**Strong directions:** behaviour harnessing (semantic quality control beyond structural checks — Böckeler's "elephant in the room"); multi-agent vs. single long-running agent (posed by Anthropic); automated harness optimization/search; judge reliability (ranking instability across judges — arXiv 2502.06193, 2603.05399). Investigation method: controlled ablation, fixed model and tasks, repeated trials with uncertainty — the method taught in Module 14 and used in `experiments/`.

**Rubric:** 3 = specific question + method aware of determinism/repetition/contamination; 2 = question without method; 1 = restates "agents will improve."
