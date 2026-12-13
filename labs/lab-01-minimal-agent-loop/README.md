# Lab 01 — Minimal agent execution loop

**Module:** [01 — Fundamentals](../../chapters/module-01/README.md) · **Level:** 1 · **Effort:** ~1.5 h

## Problem statement

You will build, from a blank file, the smallest honest agent loop: send context to a scripted model, parse tool calls, execute them, feed observations back, and stop on a final answer or a budget. No framework — just the mechanism every framework hides. Then you will break it, watch it fail, and fix the failure with a harness rule.

## Setup

```bash
pip install -e ".[dev]"   # once, from the repo root
cd labs/lab-01-minimal-agent-loop
pytest test_solution.py   # should pass against the provided solution
```

Your working file is `solution/loop.py` (start from `solution/STARTER.py` if you want the scaffold with TODOs). The lab is self-contained: it does **not** import the `harness` package — you build the loop with plain Python and a scripted model provided below.

## Learner tasks

1. **Implement `run(scripted_model, tools, max_turns)`** so that:
   - each turn: get the next scripted response
   - tool calls execute against a dict of tool handlers and the observation is appended to context
   - a text-only response ends the run with that answer
   - exceeding `max_turns` returns `("failed: budget", turns)`
2. **Handle the model asking for an unknown tool**: return the observation `TOOL ERROR: unknown tool '<name>'` and continue (no crash).
3. **Return an audit record**: `RunTrace(turns, tool_calls, events)` where `events` is a list of `(kind, data)` tuples appended at every step.

## Break step (mandatory)

Run the provided `break_payload.py` script — it hands your loop a model that, in the final turn, claims `done` without doing the work:

1. Observe your loop's output: it "succeeds". Write one sentence on why that is a lie.
2. Add a verification rule: the caller passes `acceptance: callable[RunTrace] -> bool`; the loop may only return success when it passes. Re-run the payload — now it must fail with `verification failed`.
3. Explain in a comment in your file: which of the five subsystems you just implemented (hint: verification).

## Failure injection (perform)

`break_payload.py --mode=thrash` gives a model that repeats one failing tool call forever:

1. Watch your loop hit `max_turns`. What is the final status?
2. Add a **duplicate-call guard**: if the same (tool, arguments) pair is called 3 times, abort with `failed: loop detected`.

## Expected outputs

A passing run of `pytest test_solution.py` exercises: happy path (2 tools then answer), unknown-tool recovery, budget exhaustion, the break-step verification rule, and the loop-detection guard.

## Assessment rubric

| Criterion | Pass requires |
| --- | --- |
| Loop correctness | happy path + termination conditions in tests |
| Error observations | unknown tool continues the run, no crash |
| Audit trail | events recorded at every step |
| Verification rule (break step) | lying model rejected |
| Loop guard (perform) | duplicate calls abort with `loop detected` |

## Further reading

[Module 02 lesson](../../chapters/module-02/lesson.md) (what you built, formalized) · Anthropic's essay in [research/SOURCES.md](../../research/SOURCES.md) #2 · `harness/agent.py` for the production version of your loop.
