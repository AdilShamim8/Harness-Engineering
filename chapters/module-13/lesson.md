# Lesson — Long-running agents

## 1. A practical problem

The task: "build a clone of a chat app." One agent, one prompt, one session. What happens — documented, not hypothetical — is the **one-shot**: the agent attempts too much at once, exhausts its context mid-implementation, and leaves undocumented half-finished work for whatever session comes next. The next session (fresh context, no memory) sees existing progress, makes a plausible-sounding summary of a state it doesn't understand, and declares the job nearly done: **premature victory**. Features are marked complete from unit-test-only checks: **untested completions**. The app ships looking 80% done and being 40% done.

Anthropic's essay documents this exact arc and its fix: a **two-agent pattern** — an initializer agent that sets up the working structure, and coding agents that each make incremental progress on *one* item, leaving structured state behind ([SOURCES.md #2](../../research/SOURCES.md)). This module builds that pattern in code, because it is the load-bearing wall of every multi-day agent.

## 2. Learning objectives and prerequisites

See the [module README](README.md). You need Module 05 (checkpoints, inventory) — this module is that machinery, choreographed over time.

## 3. Predict before you read

> **Prediction:** For the feature inventory, choose the format and defend it: (a) a markdown checklist the agent edits freely, (b) a JSON file with guarded status fields, (c) a database with an ORM. Rank by robustness *against the agent itself*. Check §4.2.

## 4. First-principles explanation

### 4.1 The initializer agent

The first session is special: it builds the *substrate* the task will live on. Its deliverables:

1. **`init.sh` (or equivalent)** — the reproducible setup: install, build, run, smoke-test. Later sessions must never guess how to start the app; they run the script.
2. **The feature inventory** — a structured, complete list of acceptance-testable items, all initially failing (`passes: false`).
3. **The progress record** — `claude-progress.txt` in Anthropic's build; a durable log of what each session did.
4. **The first commit** — a clean git state so every later session's diff is meaningful.

An initializer that skips any of these pushes the cost of the omission onto *every* future session, compounding.

### 4.2 The inventory: JSON, guarded — the §3 answer

Ranking: **(b) guarded JSON > (c) database > (a) free-form markdown**, for robustness *against the agent itself*:

- (b) JSON with guarded fields: the model treats structure as data, "rarely inappropriately overwrites" it (Anthropic's observed finding), and the guard rules (pass-only updates, no deletions — MiniHarness's `TaskInventory`) make weakening impossible by construction.
- (a) Markdown the agent edits freely is the *worst*: the agent rewrites prose naturally — including "clarifying" items into already-done, deleting tests it finds annoying, reordering to look complete.
- (c) A database adds transactions and queries but the *guard rules* are what provide safety — and it costs setup the initializer must do anyway. JSON + guards is the minimum complete design.

The enforcement rule that matters: **coding agents may only change status false→true** (and append notes). "It is unacceptable to remove or edit tests" — the criterion's *content* is immutable to the worker. Guarded state beats trusting the model's discipline.

### 4.3 The session routine

Every non-initializer session runs the same startup, in order:

1. `pwd`, git log, progress file — *ground truth first, not memory.*
2. Read the inventory; pick **one** highest-priority unfinished item.
3. Run `init.sh`; run the smoke test — catch inherited breakage *before* new work.
4. Implement the single item; verify against its criterion.
5. Update inventory status (false→true only) + progress record; commit — leave **clean state**: mergeable to main, no major bugs, orderly docs.

The discipline of *one item per session* exists because of the context ceiling: sessions that nibble many items do none of them verifiably. Human-style testing — using the app the way a user would (browser automation in Anthropic's build) — catches what unit tests miss.

### 4.4 Completion criteria that survive resets

Multi-day "done" needs: (1) the inventory at 100% — *with statuses set only by verification*, never by the agent's claim; (2) the full acceptance suite green from a clean checkout (`init.sh` from scratch); (3) the progress record reconciled against git history — the event log is the ground truth (Module 05). "Done" is a property of the artifacts, not of anyone's enthusiasm.

### 4.5 Checkpoint state migration: reading tomorrow's files today

A long-running system outlives its own file formats. A checkpoint written last week loads this week — by which time the fields may have grown. The naïve approach (missing fields default silently) works *forward* only, and lies about direction: an *older* reader that meets a *newer* file misreads it as missing data. The disciplined approach is versioning with an explicit migration chain — exactly what `harness/checkpoints.py` now ships:

- every checkpoint carries `schema_version` (currently 2);
- `from_dict` migrates older formats up the chain (`v0 → v1: stamp the version` for pre-versioning files, `v1 → v2: add run_id`), one small step each — migrations stay testable and reviewable;
- a file at a **newer** version than the reader is *refused loudly* ("upgrade MiniHarness first"), never silently downgraded — downgrading a future format is corruption with a smile;
- unknown fields stay a hard error: a field this reader does not know cannot be guessed, only rejected.

The two rules that matter in production: **migrations are append-only history** (each step is a pure function dict→dict, composable and unit-tested), and **the version gap you cannot cross is the one you announce** — a clear error beats a corrupted resume. Checkpoint your *schema* migrations with tests, not hope: `tests/test_checkpoint_migration.py` proves a pre-versioning file migrates to v2 losing nothing.

### 4.6 What OpenAI's build adds

The long-single-agent variant: 6+ hour agent runs inside a *harness designed for them* — per-worktree bootable apps so state resets cleanly, ephemeral local observability the agent itself queries, linters whose errors teach the next attempt, and tech-debt "garbage collection" runs so the codebase never drifts past legibility ([SOURCES.md #1](../../research/SOURCES.md)). Same principles, different choreography: inventory→progress→clean-state, executed *within* one long session by an environment that keeps re-grounding the agent.

## 5. Architecture diagram

```mermaid
flowchart TD
    subgraph S0[Session 0: initializer]
        I1[init.sh] --> I2[feature inventory<br/>JSON, guarded]
        I2 --> I3[progress record]
        I3 --> I4[first commit]
    end
    I4 --> H1[session 1: routine]
    subgraph LoopSessions[session n]
        R1[read git log + progress] --> R2[pick ONE item]
        R2 --> R3[run init.sh + smoke test]
        R3 --> R4[implement + verify]
        R4 --> R5[update inventory false->true<br/>progress + commit clean state]
    end
    H1 --> LoopSessions
    LoopSessions -.until.-> DONE[inventory 100%<br/>clean-checkout suite green]
```

## 6. Minimal runnable example

`examples/run_example.py` runs the whole pattern offline: an initializer session builds `init.sh`-equivalent state, a JSON inventory of five features and a progress record; then two work sessions each pick one item, implement it (mock model), verify against the criterion, and update the inventory the guarded way — including a *rejected attempt* to reset a passed item back to todo (the guard fires). The final board shows exactly what survived.

```bash
python chapters/module-13/examples/run_example.py
```

## 7. Realistic industry application

- **Anthropic's claude.ai-clone build**: the source of this pattern — 200+ JSON features, session startup routine, human-style testing via browser automation ([SOURCES.md #2](../../research/SOURCES.md)).
- **The walkinglabs course** ships copy-ready templates (`init.sh`, `feature_list.json`, progress log) — the pattern, packaged ([research/competitive-analysis.md](../../research/competitive-analysis.md)).
- **OpenAI's agent-first build**: long single sessions + per-worktree state + doc-gardening agents ([SOURCES.md #1](../../research/SOURCES.md)).
- **This repo's own construction** used the pattern in miniature: EXECUTION-PLAN.md (initializer output), PROGRESS.md (guarded status), one-batch-per-logical-unit commits.

## 8. Failure scenario (watch it happen)

**The inherited breakage:** session 3 starts implementing feature F, runs no smoke test, builds on a broken main (session 2 left a failing import). Its "passed" criterion was tested against local edits, not the broken base. The inventory now says passed; the app is broken. The fix is step 3 of the routine — *smoke test before new work* — plus verification from a **clean checkout**, not from the working tree. The example's second configuration omits the smoke test on purpose and shows the poisoned board.

## 9. Debugging and recovery exercise

The progress file says session 4 finished F; git log has no F commit; the inventory shows F `todo`. Three artifacts disagree. Rank them by trust, and describe the recovery.

<details><summary>Check your diagnosis</summary>

Trust order: git log (durable, tamper-resistant) > event log/progress file > inventory status (which may be stale or manipulated). Here: no commit means the work never landed — the inventory's `todo` is right, the progress note is aspirational. Recovery: mark F's notes, rebuild from main, re-verify the criterion, commit; then fix the *process* — status updates must be transactional with the commit (guard: update inventory only after verification passes, and the commit hash goes into the progress note — making the three artifacts self-reconciling).
</details>

## 10. Trade-offs and alternatives

| Decision | Upside | Cost |
| --- | --- | --- |
| One item per session | Verifiable progress; fits context; clean handoffs | Session startup overhead per item |
| Many items per session | Less overhead | One-shotting returns; unverifiable nibbles |
| Long single session (OpenAI-style) | Deep context; no handoff loss | Requires the full re-grounding apparatus; expensive to lose |
| JSON inventory + guards | Agent-proof by construction | Slightly rigid schemas |
| Markdown plans the agent edits | Flexible, human-friendly | Gets rewritten; weakest against the agent |
| Human-style testing each session | Catches what unit tests miss | Slow; needs the app bootable (init.sh) |

## 11. Security considerations

1. **The inventory is a trust boundary**: statuses set only by verification code the agent can't edit (Module 05's guarded mutations — `AGENT_MUTABLE`, frozen `passed`).
2. **Progress files are untrusted-adjacent**: they record what happened, not what's true; never let them drive privileged decisions.
3. **init.sh runs code from the repo** — treat the repo as untrusted input to setup: pin dependencies, verify checksums where practical, run in the sandbox (Module 06).
4. **Cross-session persistence is cross-session attack surface**: state the next session inherits (files, env) must be validated before use — a poisoned workspace survives you.

## 12. Common mistakes

1. Skipping the initializer's four artifacts; every later session pays.
2. Markdown checklists the agent "tidies up."
3. Two items per session "since we have context left" — the slippery slope to one-shotting.
4. Verifying against the working tree instead of a clean checkout.
5. Progress notes as marketing ("almost done!") instead of evidence pointers (commit hashes, test output).
6. No smoke test at session start — inheriting breakage and blaming the session.
7. Letting "done" be the agent's word instead of the inventory + clean-checkout suite.

## 13. Interview questions

[interview-prep.md](interview-prep.md).

## 14. Active recall and practice quiz

[quiz.md](quiz.md).

## 15. References

Primary: [SOURCES.md #1, #2](../../research/SOURCES.md) (the two canonical essays). Code: [`harness/inventory.py`](../../harness/inventory.py) (guarded inventory + `Handoff`), [`harness/checkpoints.py`](../../harness/checkpoints.py). Templates: walkinglabs' `feature_list.json` / `init.sh` / progress-log (see competitive analysis). Hands-on: [Lab 10](../../labs/lab-10-session-handoff), [Capstone C](../../capstones/c-research-agent/README.md).

## 16. Completion criteria

- [ ] Ran the example; explained why the reset attempt was rejected and why that matters
- [ ] Wrote an initializer's four artifacts for a project of yours (init, inventory, progress, first commit)
- [ ] Executed a full session routine including the pre-work smoke test (Lab 10)
- [ ] Answered §3 correctly (guarded JSON — and why markdown is the worst)
- [ ] Scored ≥ 8/10 on the quiz
