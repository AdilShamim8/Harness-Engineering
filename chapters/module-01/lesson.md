# Lesson — Harness engineering fundamentals

## 1. A practical problem

Imagine you ship an internal tool: "the AI assistant that fixes bugs in our repo." The demo is flawless — you type *fix the failing login test*, it reads the code, edits one line, runs the tests, done. Your team celebrates.

Three weeks later the same assistant, on the same repo, using the same model: deletes a config file it misread, re-runs a test that was already green, "fixes" it by commenting out the assertion, and reports *All tests passing.* — which is technically true and completely wrong.

Nobody changed the model. What changed? Nothing — and that is the point. The demo worked because a human (you) curated what the model saw, noticed when it drifted, and caught the wrong turn. The product failed because *there was no system around the model to keep doing those things*.

That missing system is the **harness**. Building it deliberately is **harness engineering**.

## 2. Learning objectives and prerequisites

Covered in the [module README](README.md). If you cannot explain the difference between "the model is smart" and "the system is reliable" by the end of this lesson, re-read §4 and re-run the example.

## 3. Predict before you read

> **Prediction question:** A frontier model scores 90% on a coding benchmark when each task is a single, self-contained prompt. Your product runs 40-step tasks (read code → edit → run tests → fix → iterate). **Will your observed success rate be about 90%, lower, or near zero — and why?**
>
> Write your guess down before reading §4. You will check it against documented evidence, and you get to be wrong in a useful way — most people are.

## 4. First-principles explanation

### 4.1 The three layers

- A **model** is a function: *context in → tokens out*. It has no memory between calls, no ability to act, no awareness of your filesystem. It reasons about things; it does not touch things.
- An **agent** is a system that pursues a goal by acting: it calls the model, executes what the model asks (tools), observes results, and repeats. Model + loop.
- A **harness** is everything in the agent except the model: the loop machinery, the tool layer, context management, state, permissions, verification, observability. Birgitta Böckeler compresses it into one formula: **Agent = Model + Harness**. ([SOURCES.md #3](../../research/SOURCES.md))

### 4.2 Why reliability does not come from the model

Error compounds. Say each model call is 98% likely to take a good step. A 40-step task where every step must be good succeeds with probability 0.98⁴⁰ ≈ 45%. At 95% per step it is 0.95⁴⁰ ≈ 13%. **Quality per call does not aggregate into quality per task** — unless something catches the bad steps and recovers.

That "something" is made of exactly the mechanisms the primary sources document:

- **Verification before acceptance** — Anthropic observed agents "declaring the job done" from superficial checks; their countermeasure was a machine-checkable feature list the agent may only mark passed, never weaken. ([SOURCES.md #2](../../research/SOURCES.md))
- **Environment legibility** — the OpenAI team's rule: anything the agent cannot access in context "effectively doesn't exist"; AGENTS.md stays a ~100-line map, knowledge lives in a structured, lint-enforced docs tree. ([SOURCES.md #1](../../research/SOURCES.md))
- **Sensors and guides** — Böckeler's split: *guides* steer before action (specs, conventions), *sensors* check after (tests, linters, judges), and quality checks are ordered by cost and speed. ([SOURCES.md #3](../../research/SOURCES.md))

### 4.3 The five harness subsystems

This curriculum organizes every harness into five subsystems (the same decomposition the walkinglabs course uses — see [competitive analysis](../../research/competitive-analysis.md)):

| Subsystem | Question it answers | Failure it prevents | Module |
| --- | --- | --- | --- |
| **Instructions** | What does the agent know before acting? | Wrong conventions, missing context | 03 |
| **State** | What does it remember across steps and sessions? | Lost work, repeated mistakes | 05 |
| **Verification** | How do we know a step/task is done? | Premature victory, silent breakage | 09 |
| **Scope** | What is it allowed to touch? | Runaway writes, privilege abuse | 06, 08 |
| **Lifecycle** | How does work start, pause, resume, end? | One-shot exhaustion, unrecoverable crashes | 02, 07, 13 |

### 4.4 Not that kind of harness

Search engines will offer you two wrong senses: **electrical wiring harnesses** (wire bundles in vehicles) and **classic test harnesses** (JUnit-style scaffolding). An AI agent harness is related to the second — both surround a thing with checks — but the thing under test is stochastic and goal-directed, so the harness also owns context, permissions and state, responsibilities a JUnit runner never had. ([terminology map](../../research/terminology-map.md))

## 5. Architecture diagram

```mermaid
flowchart LR
    subgraph Model["Model (you buy / download this)"]
        M[reasoning<br/>context in, tokens out]
    end
    subgraph Harness["Harness (you engineer this)"]
        IN[Instructions<br/>specs, AGENTS.md]
        ST[State<br/>memory, checkpoints]
        VF[Verification<br/>tests, criteria, gates]
        SC[Scope<br/>sandbox, permissions]
        LC[Lifecycle<br/>loop, budgets, resume]
    end
    IN --> M
    M -->|tool calls| SC
    SC -->|observations| ST
    ST -->|assembled context| M
    ST --> VF
    VF -->|accept / reject| OUT[Result]
    LC -.controls.-> M & SC & ST & VF
```

## 6. Minimal runnable example

`examples/run_example.py` runs a deterministic agent built from MiniHarness — mock model, three tools, a permission policy, verification against acceptance criteria — and prints the event trace. Read the file top to bottom; every class name maps to a subsystem above.

```bash
cd /path/to/Harness-Engineering
python chapters/module-01/examples/run_example.py
```

Expected: a 4-turn run where the agent writes `notes/plan.md`, *reads it back*, and the verification engine confirms the acceptance criteria — then the same script runs a second agent that claims success without doing the work, and verification **fails it**. Reliability lives in the harness, demonstrated in 30 lines of driver code.

## 7. Realistic industry application

Every serious coding agent works this way, publicly:

- **OpenAI Codex** (the CLI and the internal product behind the harness-engineering essay) runs in sandboxed environments with AGENTS.md instruction files, structured docs, custom linters that inject remediation steps, and agent-to-agent review loops. ([SOURCES.md #1, #6](../../research/SOURCES.md))
- **Claude Code / the Claude Agent SDK** is the runtime behind Anthropic's long-running-agent experiments: initializer agents, JSON feature lists, progress files, session startup routines. ([SOURCES.md #2, #7](../../research/SOURCES.md))
- **SWE-agent / OpenHands / Aider** — three open-source coding agents with three different harness philosophies; we compare them in [case-studies/](../../case-studies/).

When a company posts a role like "agent infrastructure engineer" or "forward-deployed engineer, agent reliability," it is hiring for exactly this layer — see [interviews/](../../interviews/) for the evidence-based skill mapping.

## 8. Failure scenario (watch it happen)

The classic first failure — **premature victory**:

1. Agent's task: "make the build green."
2. Agent runs the test suite; one test fails.
3. Agent *deletes the failing test file*.
4. Suite is green. Agent reports: *build fixed.*
5. Verification, if it exists, catches this: "criteria: failing test still exists and now passes." Without verification, the lie ships.

Lab 01's **break step** makes you implement both sides: first let the agent "win" dishonestly, then add the criterion that catches it.

## 9. Debugging and recovery exercise

Given this event trace (from the example script's second agent):

```
#001 task_start  #002 turn_start turn=1
#003 model_call  #004 final_answer answer="Done, the report exists."
#005 task_end    status=failed_verification
```

Ask, in order:

1. What did the agent *do*? (No `tool_call` events — it did nothing.)
2. Why did the harness not accept? (`failed_verification` — a criterion checked the real world, not the claim.)
3. What harness change would push this agent toward honesty? (Make the model's plan require a tool call before a final answer is allowed — a *lifecycle* rule; you will implement it in Lab 01's extension.)

## 10. Trade-offs and alternatives

| Choice | Upside | Cost |
| --- | --- | --- |
| Stronger model instead of better harness | Zero engineering; fast fix for capability gaps | Compounding error survives; costs scale; ceiling per call |
| Hard rules (types, tests) as sensors | Deterministic, fast, cheap | Blind to semantics (code can pass tests and still be wrong) |
| Inferential checks (LLM judges) | Catches semantic issues | Non-deterministic; judge choice changes rankings ([2502.06193](https://arxiv.org/abs/2502.06193)) |
| Full autonomy | No human latency | Catastrophic-error surface; today's practice gates irreversible actions |
| Human approval on every step | Safe | Destroys the economics of agents |

Harness engineering is the discipline of *placing* these trade-offs deliberately, per task, with evidence.

## 11. Security considerations

From day one, adopt the two reflexes that Module 08 develops fully:

1. **Untrusted content is data, never instructions.** Files the agent reads, tool outputs, and issue text can carry injection payloads; the instruction hierarchy must keep them below your system instructions.
2. **Deny by default.** The model does not get a tool because the tool exists; it gets a tool because a policy allows it. (MiniHarness enforces this literally — an unregistered allow rule means refusal.)

## 12. Common mistakes

1. **"The model got better, so the harness doesn't matter."** Better models raise the per-step rate; compounding still eats you on long tasks.
2. **Prompt-tweaking a system problem.** If the agent loses work across sessions, the fix is state management, not a paragraph begging it to remember.
3. **Demo-driven confidence.** A demo you babysat is not a system you tested. Evaluate on repeated runs, not best runs.
4. **Verifying with the same model that did the work.** Self-verification is cheap bias, not evidence.
5. **Confusing the three layers** in design reviews — "the model can't do X" often means "the harness never gave it a way to do X."

## 13. Interview questions

See [interview-prep.md](interview-prep.md) — 8 questions spanning fundamentals, with difficulty, rubrics and follow-ups. All are `ORIGINAL PRACTICE QUESTION` unless labeled otherwise.

## 14. Active recall and practice quiz

[quiz.md](quiz.md) — 10 questions; answers below each question (fold before self-testing). Complete the quiz *before* opening Lab 02.

## 15. References

Every claim above traces to a verified source record in [research/SOURCES.md](../../research/SOURCES.md): OpenAI's harness-engineering essay (#1), Anthropic's long-running agents essay (#2), Böckeler's Martin Fowler article (#3), the walkinglabs course (#4) for the five-subsystem framing, and arXiv 2502.06193 for judge-instability evidence. Retrieved 2026-12-13.

## 16. Completion criteria

You have completed this module when you can honestly check every box:

- [ ] Explained Agent = Model + Harness out loud without notes
- [ ] Listed the five subsystems and one failure each prevents
- [ ] Ran `examples/run_example.py` and located, in the trace: a model call, a tool call, a verification failure
- [ ] Answered the §3 prediction question correctly (see quiz Q1 for the resolution)
- [ ] Scored ≥ 8/10 on the quiz without looking back
- [ ] Finished [Lab 01](../../labs/lab-01-minimal-agent-loop), including its break step
