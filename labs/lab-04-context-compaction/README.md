# Lab 04 — Context window exhaustion and compaction

**Module:** [03 — Specifications and context](../../chapters/module-03/README.md) · **Level:** 2 · **Effort:** ~2.5 h

## Problem statement

An agent on a long task accumulates history until the context window explodes. You will implement region budgets, truncation, and compaction (drop-oldest + extractive summary) — then watch a run survive the same pressure that killed it without compaction.

## Setup

```bash
pytest labs/lab-04-context-compaction/test_solution.py
```

Work in `solution/context.py`. Self-contained.

## Learner tasks

1. `Budget(system, history, tool_results, scratch)` token regions (estimate: 1 token ≈ 4 chars).
2. `add_tool_result` truncates oversized results to the tool-results region with a `[truncated, N tokens dropped]` marker.
3. `messages()` assembles system → scratch → newest-history-that-fits (oldest dropped first).
4. `compact(strategy, keep_last)` — `truncate` drops old messages; `summarize` replaces them with an extractive summary (first sentences + counts — deterministic, no model).
5. Overflow accounting: `stats()` reports kept/dropped/truncated counts.

## Break step (mandatory)

`break_payload.py` runs a 30-tool-result task under a small budget in three configurations: (1) no budget at all — count the total tokens; (2) budget without compaction — observe messages silently dropped and the run losing the thread; (3) budget + compaction — the summary preserves "what I already did". Your job: explain in a comment why the summary must include the *action ledger* (which tools were called), not just content counts.

## Failure injection (perform)

`--mode=loop`: a compaction bug where the summary is dropped *by the next compaction* — your run re-calls `read_file` on an already-read file. Detect it (duplicate tool signature in the trace) and fix compaction to be idempotent: never compact away the compacted-history marker or the action ledger.

## Assessment rubric

| Criterion | Pass requires |
| --- | --- |
| Truncation | oversized results cut at region budget with marker |
| Assembly order | system first, newest history preferred |
| Compaction | drops oldest beyond keep_last, counts match |
| Ledger preservation | summary retains tool-call record (loop stays broken) |
| Determinism | identical runs → identical assembled contexts |

## Further reading

[Module 03 lesson](../../chapters/module-03/lesson.md) · Anthropic's essay ([SOURCES.md #2](../../research/SOURCES.md)) on one-shotting · `harness/context.py`.
