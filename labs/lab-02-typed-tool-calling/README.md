# Lab 02 — Typed tool calling and schema validation

**Module:** [04 — Tools, MCP and skills](../../chapters/module-04/README.md) · **Level:** 1 · **Effort:** ~2.5 h

## Problem statement

A stringly-typed tool accepts anything and fails downstream. You will build the typed tool layer yourself — schemas, validation with model-actionable errors, result normalization — then convert a dangerous generic tool into safe typed tools, and watch model mistakes become one-step corrections instead of downstream chaos.

## Setup

```bash
pip install -e ".[dev]"
pytest labs/lab-02-typed-tool-calling/test_solution.py
```

Work in `solution/typed_tools.py` (scaffold: `solution/STARTER.py`). Self-contained; no `harness` import.

## Learner tasks

1. **`define_schema(...)`**: declare tools with typed parameters (`str`, `int`, `bool`) and required flags.
2. **`validate(schema, arguments) -> list[str]`**: every problem as a human-readable, actionable message (missing required, wrong type, unknown parameter).
3. **`execute(tools, name, arguments)`**: validate first; only run the handler when valid; never let handler exceptions escape — return a normalized error result instead.
4. **Normalize results**: non-serializable outputs become strings (assembly never crashes).
5. **Convert the dangerous tool** (break step): replace `run_report_job(command: str)` with typed tools `run_report(kind: str, days: int)` and `email(to: str, subject: str)`.

## Break step (mandatory)

`break_payload.py` drives your layer with three model mistakes — wrong type (`days: "many"`), missing required, unknown parameter — and one injection attempt (`command: "run; rm -rf /"`). Before your fix, the generic tool "executes" it (a print, safely). After: the same attempt fails schema validation on *typed* tools, and each of the three mistakes is corrected in exactly one round trip by reading your error message alone.

## Failure injection (perform)

`--mode=crash`: a handler that raises. Your `execute` must return a structured error result (not propagate), and the error message must contain the exception type — the model needs the class of failure to decide its next move.

## Assessment rubric

| Criterion | Pass requires |
| --- | --- |
| Validation messages | actionable per-problem strings (tests assert exact substrings) |
| Permanent vs. transient | schema failures return error results; handler crashes return error results with type names; neither crashes the caller |
| Normalization | non-serializable handler output stringified |
| Break-step conversion | the injection attempt cannot be expressed by the typed tools |

## Further reading

[Module 04 lesson](../../chapters/module-04/lesson.md) · `harness/tools.py` (the production version) · StruQ ([2402.06363](https://arxiv.org/abs/2402.06363)) for instructions-vs-data at the API level.
