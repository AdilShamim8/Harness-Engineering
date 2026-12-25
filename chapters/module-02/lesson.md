# Lesson — Agent loops and lifecycle

## 1. A practical problem

A support-agent team ships a triage bot. In staging it answers in one turn: read the ticket, reply. In production, tickets have attachments. The bot reads an attachment, gets an error, tries again, gets the same error, tries again… Sixty-two tool calls later, the turn budget (which they never set) is whatever the platform default is, the customer has waited four minutes, and the log says the run "ended" with no answer at all.

Nobody wrote a loop; the framework gave them one. Nobody set a budget; the platform picked one. Nobody defined termination; the run just… stopped. This module is about those decisions — because **the loop is the product**.

## 2. Learning objectives and prerequisites

See the [module README](README.md). You should have run Module 01's example and recognized `model_call`, `tool_call` and `tool_result` events in a trace.

## 3. Predict before you read

> **Prediction:** You must stop a runaway agent *safely*. Rank these three mechanisms by how safely they stop it: (a) kill the process, (b) stop feeding the loop after the current tool call finishes (check a cancellation flag between steps), (c) let the model hit its context limit.
>
> Commit to an order and a reason. The answer is in §4.5.

## 4. First-principles explanation

### 4.1 The turn, decomposed

One turn of the minimal agent loop (MiniHarness's `agent.py`, ~50 lines):

```mermaid
sequenceDiagram
    participant U as Task
    participant C as Context
    participant M as Model
    participant P as Permissions
    participant T as Tools
    participant E as Events
    U->>C: add task prompt
    loop until stop condition
        C->>M: messages + tool schemas
        M-->>E: response (text or tool_calls) + usage
        alt tool calls present
            loop each tool call
                M->>P: check(name, args)
                P-->>T: allow / deny / ask
                T-->>C: observation (result or error)
            end
        else no tool calls
            M-->>U: final answer
        end
        C->>E: budgets, compaction, turn counter
    end
```

Every stage is a decision point a harness owns. The model's only job inside the turn is *choose*; everything else — validating, allowing, executing, recording, deciding whether to continue — is harness work.

### 4.2 Control plane and execution plane

Engineers describe that split with two words: the **control plane** decides, the **execution plane** acts. The terms come from network engineering — routing decisions vs packet forwarding — and agent harnesses use them the same way.

**What problem does the split solve?** Mixed code. When the loop, the policy checks and the tool bodies live in one function, every change risks both a wrong decision and a wrong action, and neither can be tested alone.

**What happens without it?** The classic symptom: a retry policy buried inside a tool body. The tool decides *when* to retry (a control-plane decision) while also *doing* the work (execution plane). Move that tool to another harness and the policy silently travels with it — or worse, does not, and behavior differs per call site.

**The simplest mental model:** a courtroom and a workshop.

```mermaid
flowchart LR
    subgraph CP["Control plane — decides"]
        L[Agent loop]
        P[Permission policy]
        S[State + budgets]
        V[Verification]
    end
    subgraph EP["Execution plane — acts"]
        T[Tools]
        W[Sandbox / workspace]
        X[External systems]
    end
    L -->|"proposed action"| P
    P -->|"allowed"| T
    P -->|"denied"| L
    T --> W
    T --> X
    T -->|"observation (data, never commands)"| S
```

- **Control plane** (the courtroom): the agent loop, permission policy, state and checkpoints, budget enforcement, verification. Pure decisions: *should we continue, is this allowed, is it done?*
- **Execution plane** (the workshop): tools, sandboxes, the workspace, external systems. Pure effects: *do the thing and report what happened.*

Three practical payoffs:

1. **Testability** — you can unit-test the courtroom without the workshop: MiniHarness's permission tests decide against a fake tool and never execute anything.
2. **Recovery** — the courtroom holds the state; if the workshop burns down (crash, timeout, kill), you rebuild execution and resume from the checkpoint, because decisions were never lost.
3. **Security** — the *only* path from decision to effect is through the permission gate. An action that exists in the execution plane but not under a policy is unreachable by design — that is least privilege enforced by architecture, not by vigilance.

**Where the boundary runs in MiniHarness:** `harness/agent.py` (loop, the control plane), `harness/tools.py` + `harness/sandbox.py` (execution plane), with `harness/permissions.py` as the explicit gate between them. One rule keeps it clean: **the execution plane never talks to the model and never changes its own permissions** — observations flow back as *data*, decisions stay in the control plane.

**Production trade-off:** the split costs an indirection layer (every action crosses a gate). In quick scripts that cost is annoying; in production it is the cheapest insurance you will ever buy. LangGraph's graph-runtime vs node-execution split and Claude Code's permission-gated tool layer are both this same architecture in shipped form.

**Where cross-cutting concerns go: middleware.** Production loops need rate limiting, redaction, custom audit — concerns that are neither the gate's job nor any single tool's job. The pattern is a *middleware chain around execution* (`harness/middleware.py`): `pre` hooks run in registration order before a call executes (and can deny it, with a reason, or transform its arguments); `post` hooks run in reverse order over the rendered result the model will see — the onion, unwinding. Two properties keep it safe and reproducible: middleware **wraps execution but never replaces the gate** (it sees calls only after validation and the permission policy approved them; it can add restrictions, never lift them), and the chain is an **ordered list, not a soup of hooks** — deterministic order means byte-identical traces. Shipped with it: a per-tool `RateLimiter` (the OWASP LLM10 unbounded-consumption control at the call level) and a `RedactingMiddleware` (the second redaction site for OWASP LLM02, scrubbing tool results before they enter context). The Agents SDK's guardrails are this pattern in framework clothing: validation and safety checks around execution, fail-fast.

### 4.3 Termination is a policy, not an accident

A run ends in exactly one of these states — design them explicitly:

| State | Trigger | Who decides |
| --- | --- | --- |
| `completed` | model returns a final answer without tool calls | model choice, harness accepts |
| `verified` / `failed_verification` | acceptance criteria evaluated against artifacts | harness (Module 09) |
| `failed` | turn budget exhausted, model script exhausted, unrecoverable error | harness |
| `interrupted` | human, scheduler or crash paused the run | outside the loop |

MiniHarness records all four as `RunResult.status`. If your framework offers only "stopped," you cannot measure reliability — you cannot even count failures.

### 4.4 Budgets: turns, tokens, tools, time

Four orthogonal budgets prevent four different runaways:

- **Turn budget** — maximum loop iterations; prevents infinite loops.
- **Token budget** — context and generation caps; prevents context explosions (Module 03).
- **Tool budget** — per-tool and total call caps; prevents ping-pong retries (the support-bot failure above).
- **Time budget** — wall-clock deadlines; prevents slow-forever runs. Enforced at the *process* level in real systems (Module 06), cooperatively in teaching runtimes.

Budget exhaustion is not an error — it is a *finding*: the harness says "this task did not fit," which routes to better decomposition (Module 07), more context (Module 03) or human escalation.

### 4.5 Cancellation, async, and the answer to §3

Correct ranking: **(b) safely > (a) dangerously > (c) never acceptable.**

- **Cooperative cancellation (b):** check a cancellation flag between steps; finish the current tool call; persist state (Module 05) so the run can resume. Clean, auditable, resumable.
- **Hard kill (a):** sometimes necessary (hung subprocess, runaway spend), but you lose everything not yet persisted — hence checkpoint *before* risky operations, not after.
- **Context-limit "termination" (c):** the worst — the run dies of memory exhaustion, the agent cannot summarize its way out (Böckeler: uncontrolled compaction), and you learn nothing.

Asynchronous execution follows the same discipline: async buys concurrency (Module 11), not exemption from budgets. A cancelled `asyncio.Task` must still produce a checkpoint if you want to resume it.

### 4.6 Structured outputs

Tool calls from the model are machine-consumed, so they arrive structured: name + typed arguments (JSON). Your obligations: validate *before* executing (Module 04), and normalize tool *results* before they enter context (string or JSON, truncated under budget). "The model produced a string that looked like JSON" is a bug class, and schema validation at the boundary kills it.

### 4.7 The event log is the ground truth

Every stage above appends an event. The trace is not logging garnish — it *is* the run: derive state from it (Module 05), replay it (Module 10), evaluate over it (Module 09), diff two runs with it (Module 14). In MiniHarness, two identical runs produce byte-identical logs — that property is what makes harness behavior testable at all.

## 5. Architecture diagram

The loop with its guards — this is the diagram to internalize for the rest of the course:

```mermaid
flowchart TD
    S[task start] --> AS[assemble context<br/>budget check]
    AS --> MC[model call]
    MC -->|tool_calls| PERM{permission<br/>allow / deny / ask}
    PERM -->|allow| RETRY[execute tool<br/>retry if idempotent]
    PERM -->|deny| OBS[observation: denied]
    RETRY --> OBS[observation: result / error]
    OBS --> EV[record event]
    EV --> LOOP{turn budget<br/>left?}
    LOOP -->|yes| AS
    LOOP -->|no| FAIL[failed: budget exhausted]
    MC -->|text only| FIN[final answer]
    FIN --> VER{verification<br/>criteria?}
    VER -->|pass| DONE[verified]
    VER -->|fail| FAILV[failed_verification]
    EV -.checkpoint.-> CPS[checkpoint store]
```

## 6. Minimal runnable example

`examples/run_example.py` runs the *same* task through three loop configurations, using MiniHarness:

1. **Healthy loop** — three turns, tool calls, verified completion.
2. **Thrashing loop** — a scripted model that repeats one failing tool call forever; you watch the turn budget stop it and read the resulting `failed` status with the error `turn budget exhausted`.
3. **Interrupted loop** — `interrupt_after=1` pauses mid-run; you see `interrupted` status and the checkpoint-friendly state that remains.

```bash
python chapters/module-02/examples/run_example.py
```

## 7. Realistic industry application

- **SWE-agent** built its research reputation on *the loop itself*: its "ACI" (agent-computer interface) is a curated tool set plus a bounded shell, explicitly designed because a raw bash loop thrashes. ([case study](../../case-studies/swe-agent.md))
- **Claude Code / Agent SDK** exposes the loop as a product: hooks between steps, permission gates, context compaction at boundaries, session resumption.
- The OpenAI essay's single agent runs lasting 6+ hours are *loop engineering*: every mechanism in their post (linters as feedback, ephemeral observability, bootable per-worktree apps) exists to keep a long loop inside guardrails. ([SOURCES.md #1](../../research/SOURCES.md))

## 8. Failure scenario (watch it happen)

The **ping-pong loop**: model calls `read_file`, gets `TOOL ERROR: not found`, decides to "retry" by calling again with the same args — forever. In the example script, configuration 2 shows exactly this: 10 identical `tool_call` events, 10 `tool_error` events, then `failed: turn budget exhausted`. The trace makes the pathology obvious in a way no amount of live-watching would: *ten identical calls, zero adaptation*.

Fixes you will implement in Lab 02: (1) tool budget per unique argument-set (repeat → escalate), (2) turn budget, (3) the observation text itself telling the model what to do differently ("file not found — use list_files first").

## 9. Debugging and recovery exercise

Given this trace fragment:

```
#014 turn_start turn=7
#015 model_call prompt_tokens=8120 completion_tokens=5
#016 tool_call name=search arguments={"q": "cache invalidation"}
#017 tool_result ok=True
#018 turn_start turn=8
#019 model_call prompt_tokens=8246 completion_tokens=5
#020 tool_call name=search arguments={"q": "cache invalidation"}
```

Diagnose: (1) What is the model doing? (2) What is the harness failing to do? (3) Name two loop-level interventions and one context-level one.

<details><summary>Check your diagnosis</summary>

(1) Repeating an identical successful-but-unhelpful call — no memory of trying it (state), no plan. (2) The harness lets identical calls through without deduplication or escalation, and the observation text gives no direction. (3) Loop: per-argument-set call cap, or inject "you already searched this" into the next observation; context: a scratchpad note "searched X — did not answer" (Module 03).
</details>

## 10. Trade-offs and alternatives

| Decision | Upside | Cost |
| --- | --- | --- |
| Higher turn budget | Fewer false "failed" tasks | Longer wall-clock, more spend, hides decomposition problems |
| Lower turn budget with forced summarize-and-continue | Cheap guardrail | Loses in-flight work at the boundary |
| Streaming (partial) model output into the loop | Faster perceived latency, early cancellation | Complexity; partial outputs complicate parsing/verification |
| Sync loop vs. async from day one | Sync is simpler to test deterministically | Async needed for concurrency (Module 11) — MiniHarness stays sync on purpose |
| Framework loop vs. hand-rolled | Framework gives you the boring parts | You inherit its budget/termination defaults — often invisible until production (§1) |

## 11. Security considerations

1. **The loop is an amplification channel**: a malicious prompt-injection payload only needs to steer *one* turn to make the loop repeat the damage (e.g., re-exfiltration each iteration). Budgets cap the blast radius.
2. **Denied tool calls must change behavior.** If the observation after a denial doesn't change what the model does next, your policy is a speed bump, not a boundary (Module 08).
3. **Cancellation is a security feature.** The kill switch (human or automatic) belongs in the loop design, not the postmortem.

## 12. Common mistakes

1. Treating termination as "when the model stops asking for tools" — that is one signal, not a policy.
2. No turn budget in staging because "tasks are short there."
3. Not persisting anything between turns — making every interruption a full restart.
4. Confusing "async" with "parallel-safe" (Module 11 will hurt if you skip this).
5. Building the loop before the event log, then retrofitting observability. Log-first.
6. Retrying non-idempotent tools on timeout — you buy duplicates (Module 07).

## 13. Interview questions

[interview-prep.md](interview-prep.md) — 8 questions on loops, budgets, termination, async.

## 14. Active recall and practice quiz

[quiz.md](quiz.md) — 10 questions with folded answers.

## 15. References

MiniHarness source: [`harness/agent.py`](../../harness/agent.py) (the loop), [`harness/events.py`](../../harness/events.py) (the trace), [`harness/retry.py`](../../harness/retry.py). Primary essays in [research/SOURCES.md](../../research/SOURCES.md) #1–#3. Case studies: [SWE-agent](../../case-studies/swe-agent.md) (bounded tool interface), [Codex](../../case-studies/openai-codex.md) (long single-agent runs).

## 16. Completion criteria

- [ ] Drew the loop from memory, including permission and budget checkpoints
- [ ] Ran the example and explained why configuration 2 ends `failed` while configuration 3 ends `interrupted`
- [ ] Listed the four budgets and the runaway each prevents
- [ ] Answered the §3 prediction correctly
- [ ] Scored ≥ 8/10 on the quiz
- [ ] Built the loop yourself in [Lab 02](../../labs/lab-02-typed-tool-calling), including its break step
