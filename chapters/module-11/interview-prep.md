# Module 11 — interview prep

Provenance: **ORIGINAL PRACTICE QUESTION** unless noted.

---

**Q1.** *(distributed systems · senior · hard)* "Design a system where three agents refactor one codebase in parallel. Where do the race conditions live?"

**Expected answer:** The artifacts (shared files), the coordination state (who owns what), and the merge boundary. Design: coordinator assigns ownership (files/dirs per agent — per-worktree pattern), shared event log with correlation ids, leases+epochs for claims, invariant checks post-merge (tests, API surface), agent-to-agent review instead of concurrent writes. Races die by structural separation, not by locking discipline.

**Rubric:** 3 = ownership + worktrees + epochs + post-merge invariants; 2 = "use git"; 1 = "they can merge conflicts."
**Follow-up:** "The coordinator dies mid-assignment. What's the recovery?" (Epoch bump, stale claims rejected, orphaned tasks reassigned via the lease table.)

---

**Q2.** *(distributed systems · mid · medium)* "Two agents both updated the same file and both 'succeeded.' What happened, and how do you make it impossible?"

<details>
<summary>Expected answer</summary>

Lost update: each agent read-then-wrote; last writer clobbered the first; both traces are individually honest — only the shared log shows the overlap. Make it impossible by ownership assignment (no shared artifacts) or content-hash preconditions (compare-and-swap: writes based on stale reads are rejected).
</details>

**Rubric:** 3 = mechanism + CAS alternative + the shared-log forensics point; 2 = "they raced"; 1 = "add a lock."

---

**Q3.** *(distributed systems · junior · easy)* "Why do agent swarms deadlock like databases do?"

<details>
<summary>Expected answer</summary>

Same structure: cyclic wait on shared resources. Agents hold one artifact and request another; the other holds that and wants the first. Agent extras: coordination happens over natural language and conventions, which are probabilistic — hence prevention (ownership) must be enforced mechanically, not socially.
</details>

**Rubric:** 3 = cyclic-wait mechanism + enforcement point; 2 = "resource conflicts"; 1 = "agents are slow."

---

**Q4.** *(distributed systems · senior · medium)* "You inherit a multi-agent pipeline with no coordinator — agents coordinate by writing status to a shared JSON file. It breaks weekly. What do you do first?"

**Expected answer:** Diagnose first (which failure mode — from the trace: overlapping writes, stale reads, split-brain?), then likely: make writes atomic (temp+rename or CAS via content hash), add leases+epochs or a coordinator for ownership, correlation ids in the shared log, and structured handoff records replacing status-file politeness. First *single* action: add the event log with correlation ids — you cannot fix what you cannot see.

**Rubric:** 3 = diagnose-then-fix order + observability first + CAS/leases; 2 = "add a lock or a queue"; 1 = rewrite everything.
**Follow-up:** "Why not migrate to a message queue immediately?" (Ordering of operations: observe, then contain, then migrate — and a queue alone doesn't fix ownership.)

---

**Q5.** *(distributed systems · mid · medium)* [DERIVED FROM PUBLIC JOB REQUIREMENTS] "Implement a minimal lease mechanism with epochs. Sketch the API."

**Strong sketch:**

```python
class LeaseTable:
    def __init__(self):
        self.epoch = 0
        self.claims = {}  # resource -> (owner, epoch)

    def restart(self):                # coordinator restart: invalidate everything
        self.epoch += 1

    def acquire(self, resource, owner) -> bool:
        claim = self.claims.get(resource)
        if claim is None or claim.epoch != self.epoch:   # stale/absent
            self.claims[resource] = (owner, self.epoch)
            return True
        return claim.owner == owner                        # renewal

    def release(self, resource, owner) -> bool:
        claim = self.claims.get(resource)
        if claim and claim.owner == owner and claim.epoch == self.epoch:
            del self.claims[resource]
            return True
        return False                                      # stale claim: no-op
```

Plus: expiry timestamps, per-agent identities (not just names), and audit events on acquire/release.

**Rubric:** 3 = epoch invalidation on restart + identity + stale-release no-op; 2 = basic lock map; 1 = "use Redis."

---

**Q6.** *(agent architecture · senior · hard)* "Take a position: when do multi-agent systems beat one long-running agent?"

**Expected answer:** When artifacts are naturally disjoint (parallelizable, ownership-clean) — per-file/per-module work; when specialization pays for itself (different contexts/tools per role, smaller windows each); when verification benefits from independent reviewers (agent-to-agent review loops — the documented-success pattern). One long agent wins when the task is sequential and context-heavy, when coordination would cost more than the parallelism saves, and when you cannot express clean ownership. Evidence honesty: Anthropic marks the general question open; OpenAI's win was review loops, not swarms.

**Rubric:** 3 = artifact-shape criterion + review-loop pattern + evidence honesty; 2 = "parallel is faster"; 1 = dogma either way.

---

**Q7.** *(distributed systems · mid · easy)* "What's wrong with 'the agents will figure out the division of work themselves'?"

<details>
<summary>Expected answer</summary>
Natural-language coordination is stochastic, unauditable, and fragile under prompt drift and injection — you get emergent ownership at best and lost updates at worst. Assignment is a harness responsibility with mechanical enforcement; if agents negotiate, the negotiation must produce *structured claims* the harness validates.
</details>

**Rubric:** 3 = mechanism-not-hope + structured claims; 2 = "it's unreliable"; 1 = "modern models handle it."

---

**Q8.** *(security · senior · medium)* "One agent in a five-agent pipeline gets prompt-injected. Contain the damage."

**Expected answer:** Blast radius by construction: per-agent workspaces and per-agent credentials (least privilege per role — the injected coder cannot email, the injected writer cannot push); ownership keeps its writes confined to its artifacts; invariant checks (post-merge verification) catch poisoned artifacts; the shared log's cross-agent writes are audited; quarantine the agent (revoke lease, freeze artifacts, replay its trace) and reassign its tasks. Key framing: containment must be designed *before* the injection — an agent with pipeline-wide privileges poisons everyone.

**Rubric:** 3 = per-agent privilege + quarantine + verification catch; 2 = "turn it off"; 1 = "prompt it to ignore injections."
