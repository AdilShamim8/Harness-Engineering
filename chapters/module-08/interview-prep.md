# Module 08 — interview prep

Provenance: **ORIGINAL PRACTICE QUESTION** unless noted.

---

**Q1.** *(security · mid · medium)* "Explain prompt injection to a product manager, then explain your defense plan."

**Expected answer (PM layer):** untrusted content the agent reads can contain instructions, and the model can't reliably tell content from commands — so anyone whose page/file/email the agent reads can steer it. Defense plan: structure (the agent physically cannot do what it doesn't have tools for), gates (a human approves irreversible actions), sandbox (no network, no exfiltration), and monitoring. Emphasize: no single fix; a stack.

**Rubric:** 3 = clear non-technical framing + layered plan with structural first; 2 = technical jargon dump; 1 = "we sanitize inputs."

---

**Q2.** *(security · senior · hard)* "You can change exactly one thing in an agent that reads untrusted web pages and has 12 tools. What do you change?"

**Expected answer:** Reduce capability: cut the tool set to the minimum the task needs (ideally read-only + output writing to a sandboxed workspace). Rationale: injection succeeds only through capability; everything else (prompts, filters, judges) is probabilistic. Bonus: state the measurement — capability audit per task (arXiv 2606.20023 found over-provisioning is the norm).

**Rubric:** 3 = capability-first with measurement plan; 2 = "add a gate"; 1 = "prompt it to be careful."
**Follow-up:** "The task genuinely needs email. Now what?" (Approval gate with rich context + rate limits + recipient allowlist + fail-closed.)

---

**Q3.** *(security · mid · medium)* "Design the approval-gate UX for destructive tool calls in an autonomous agent."

**Expected answer:** Show: exact arguments, target, provenance (which untrusted content influenced this — trace link), risk flags, blast radius. Batching for routine (approve all `write_file` in workspace), fast-path block for anomalies, timeout = fail-closed deny with notification, one-click "approve once / always for this task / never." Escalation ladder: auto → human → on-call.

**Rubric:** 3 = provenance link + batching + fail-closed + the rubber-stamping risk; 2 = modal dialog; 1 = "email an admin."
**Misconception to catch:** treating friction as safety — fatigue defeats gates.

---

**Q4.** *(security · junior · easy)* "What is the instruction hierarchy and why doesn't it fully solve injection?"

<details>
<summary>Expected answer</summary>

System prompt > repo files > user input > tool/file/web content. It separates channels so untrusted content never formally overrides instructions — but the model still reads the payload's words, and models are imperfect at ignoring persuasive content in the data channel. It's a necessary layer, not a solution; combine with capability limits and gates.
</details>

**Rubric:** 3 = tier order + the honest limitation; 2 = tier order only; 1 = "it solves it."

---

**Q5.** *(security · senior · hard)* "Your agent was caught exfiltrating via commit messages (public repo, attacker watches). Threat-model this channel and close it."

**Expected answer:** Channel: any output that leaves the sandbox (files, emails, commits, webhooks, DNS, timing). Payload: encoded data in commit text. Capabilities to audit: git push, anything sync (CI logs, status APIs). Closes: egress allowlist (deny code-hosting push for analysis agents), content inspection on outbound diffs (entropy/base64 heuristics), task-scoped credentials that *cannot* push, rate-limited writes, and alerting on high-entropy outbound content. Generalize: enumerate output channels; the attacker does.

**Rubric:** 3 = channel enumeration + layered closes + generalization; 2 = "inspect commit messages"; 1 = "block git."

---

**Q6.** *(security · mid · medium)* "Fail-open vs fail-closed — give three agent scenarios and the right choice for each."

**Expected answer:** Approval timeout on destructive call → fail closed (deny + notify). Sandbox fails to start → fail closed (don't run unsandboxed). Search provider down during summarization → fail *open* is acceptable (degraded answer with citation caveat) — availability vs. safety trade. The rule: destructive/irreversible → closed; read-only/degraded-mode → open with disclosure.

**Rubric:** 3 = rule + three correct calls incl. one legitimate fail-open; 2 = "fail closed always"; 1 = no distinction.

---

**Q7.** *(security · mid · medium)* [DERIVED FROM PUBLIC JOB REQUIREMENTS] "Write the permission policy for: analysis agent over customer support tickets, outputs go to a shared report directory."

**Strong sketch (MiniHarness rules):**

```python
policy = PermissionPolicy([
    Rule("search_tickets", "allow", "read-only search"),
    Rule("get_ticket", "allow", "read-only"),
    Rule("write_file", "allow", "reports only",
         argument_constraint=lambda a: str(a.get("path", "")).startswith("reports/")),
    Rule("send_email", "ask", "approval required"),
    Rule("*", "deny", "default deny"),
])
```

Plus: no shell, no network tools, secrets not mounted, ticket content stays untrusted tier.

**Rubric:** 3 = deny-default + argument constraint + tier hygiene; 2 = allowlist only; 1 = allow everything, "we trust the model."

---

**Q8.** *(security · senior · medium)* "Should you train or fine-tune injection resistance into your agent's model (StruQ/SecAlign-style)? Take a position."

**Expected answer:** Defense-in-depth yes, primary defense no. Training-time resistance (structured query training, preference optimization) measurably helps but is partial, model-controlled (you may not own the model), and an arms race. If you control the stack: structural defenses (capability, gates, sandbox) are the foundation; trained resistance is one more layer on top. If you *only* control prompts (API-only product), model-side resistance matters more — know which situation you're in.

**Rubric:** 3 = conditional position tied to control of the stack; 2 = "both are good"; 1 = dogma either way.
