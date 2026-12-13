# Module 06 — interview prep

Provenance: **ORIGINAL PRACTICE QUESTION** unless noted.

---

**Q1.** *(sandboxing · mid · medium)* "I spawn agent code with `subprocess.run(...)`. Is that sandboxed? Defend your answer precisely."

**Expected answer:** It is process isolation only: crash containment and lifetime control. Same user/fs/network/kernel; inherited env. Enumerate what a boundary must bound (fs, network, processes, resources, kernel) and show subprocess bounds none of them. Fix: container with namespaces, no host mounts, default-deny network, quotas.

**Rubric:** 3 = precise enumeration + what would fix it; 2 = "not really a sandbox"; 1 = "yes, it's a separate process."
**Follow-up:** "What *is* subprocess good for in an agent harness?" (Crash isolation, timeouts via kill, streaming output, exit codes.)

---

**Q2.** *(sandboxing · senior · hard)* "Design the execution environment for an internet-exposed agent that writes and runs code on user-submitted tasks."

**Expected answer:** MicroVM or gVisor per task (hostile multi-tenant → kernel surface matters); workspace bind-mount only; no host secrets, task-scoped credentials; default-deny network + allowlist egress proxy with logging; CPU/mem/wall-clock quotas; ephemeral — destroyed after the task; full audit of observations/writes; pinned images; patch cadence for the runtime itself.

**Rubric:** 3 = covers fs/net/resources/kernel/audit + ephemerality; 2 = container, no kernel story; 1 = "use Docker."
**Follow-up:** "A user complains the agent can't install their package. What do you allow?" (Pinned mirror of the package index — not general egress.)

---

**Q3.** *(sandboxing · mid · easy)* "What's the difference between MiniHarness's WorkspaceSandbox and a real sandbox?"

<details>
<summary>Expected answer</summary>

A policy boundary over the tool API: path-traversal-proof resolution means *tools cannot express* out-of-workspace writes. It does not constrain arbitrary code execution — a subprocess escapes it trivially. A real sandbox is enforced by the OS/environment below the agent's reach. The docstring says so, because mislabeling teaching tools as security tools is how breaches happen.
</details>

**Rubric:** 3 = policy vs. OS boundary + escape path; 2 = "it's weaker"; 1 = no distinction.

---

**Q4.** *(sandboxing · senior · medium)* "Network policy: full block vs. allowlist proxy. Argue for the one you'd ship."

**Expected answer:** Allowlist. Full block breaks legitimate tasks → users bypass the sandbox entirely (the observed failure mode). Allowlist preserves function with safety: pinned package index, task-approved hosts, logged flows, local mirror for stability. Block remains right for specific task classes (pure computation on untrusted data).

**Rubric:** 3 = names the bypass failure mode + concrete proxy design; 2 = "allowlist is better"; 1 = one-sided dogma.

---

**Q5.** *(sandboxing · mid · medium)* "Why do coding agents use one git worktree per task?"

<details>
<summary>Expected answer</summary>

Parallelism without checkout conflicts; clean per-task state; `git diff` per worktree is the audit trail; easy reset. Shared checkouts serialize agents and mix diffs — the review surface becomes unreadable.
</details>

**Rubric:** 3 = all three: parallel, clean, auditable; 2 = "avoids conflicts"; 1 = git trivia.

---

**Q6.** *(sandboxing · junior · easy)* "Rank by isolation strength: container, microVM, subprocess, same-process function call."

<details>
<summary>Expected answer</summary>

Same-process (none) < subprocess (crash isolation only) < container (fs/net/process/quotas; kernel escapes remain) < microVM (own kernel). Bonus: the ladder position maps to threat-model cost — hostile multi-tenant work goes microVM.
</details>

**Rubric:** 3 = correct order + why each step up costs; 2 = order only; 1 = scrambled.

---

**Q7.** *(production debugging · senior · hard)* "Your agent's sandboxed tests fail intermittently: 'network unreachable' — but the task needs no network. What's going on?"

**Expected answer candidates:** package resolution sneaking into test execution (no pinned deps → pip install at test time hits the allowlist); telemetry/analytics in the code under test; DNS timeouts misreported; a dependency phoning home. Method: log every denied flow with the triggering stack, pin dependencies in the image, and fail *deterministically* in offline mode — intermittent network-dependent failures in "offline" tests indicate dependency drift, and the fix is reproducibility, not opening the network.

**Rubric:** 3 = systematic candidate list + method + reproducibility fix; 2 = "check DNS"; 1 = "allow the network."
**Follow-up:** "How do you make this failure mode impossible by construction?" (Pin everything; offline CI that fails on any socket — like this repo's `test_offline.py`.)

---

**Q8.** *(sandboxing · senior · medium)* [DERIVED FROM PUBLIC JOB REQUIREMENTS] "What's your position on giving agents shell access at all?"

**Expected answer:** Depends on what restores the guarantees: interactive human-approved use — shell is fine (human is the policy engine); autonomous loops — a scoped restricted shell (allowlisted commands) or narrow typed tools, in a real sandbox, with audit. Generic shell in autonomous mode without isolation is the single most common agent breach pattern. The honest framing: shell access is a *policy decision with an isolation requirement*, not a yes/no.
**Rubric:** 3 = conditional design with isolation requirement; 2 = "no, too dangerous" absolutism; 1 = "yes, it's flexible."
