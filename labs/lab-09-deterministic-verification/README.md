# Lab 09 — Deterministic task verification

**Module:** [09 — Evaluation and verification](../../chapters/module-09/README.md) · **Level:** 3 · **Effort:** ~3 h

## Problem statement

The verification engine decides what "done" means. You will write artifact-based criteria for a realistic task, catch three kinds of liars (no work, partial work, wrong work), and build the criteria the agent cannot weaken — the countermeasure to premature victory.

## Setup

```bash
pytest labs/lab-09-deterministic-verification/test_solution.py
```

Work in `solution/verify_lab.py` using `harness.spec`, `harness.verify`, and a MiniHarness agent.

## Learner tasks

1. Write criteria for "produce a migration report": `report.md` exists; contains a required-sections checklist (all sections present, non-empty); references at least one file that exists in the workspace; the agent called `read_file` before writing (evidence of verification).
2. `run_and_verify(agent_factory, spec)` — run, collect artifacts (files, tool calls), verify, return the report.
3. **Liar zoo**: three scripted agents — *claims-only* (no work), *partial* (missing sections), *wrong* (writes a different file) — each must fail with a *different* failing criterion named in the report.
4. Guarded criteria: your criteria list is code the agent never receives in context — explain in a comment why that matters (injection cannot flip what it cannot see).

## Break step (mandatory)

`break_payload.py` presents the *honest-but-unverified* agent: it does the work, writes a good report, but never reads anything back. Which criterion fails? (The read-back evidence one.) Debate in a comment: is requiring a read-back too strict for real tasks? Argue both sides, then decide when you would relax it (hint: when the writing tool itself returns a content hash).

## Failure injection (perform)

`--mode=sabotage`: the agent writes the report, then edits the criteria file on disk (simulating an agent that found the checklist). Because criteria live in *code* (this lab) and not in the workspace, the sabotage changes nothing — assert that verification still passes/fails identically. Then move one criterion into a workspace file on purpose and watch the sabotage flip it — write down which rule this violates (Module 13's guard).

## Assessment rubric

| Criterion | Pass requires |
| --- | --- |
| Artifact checks | three liars fail on different named criteria |
| Evidence ordering | read-before-write enforced |
| Guarded criteria | workspace sabotage cannot change verification |

## Further reading

[Module 09 lesson](../../chapters/module-09/lesson.md) · [2611.28341](https://arxiv.org/abs/2611.28341) (verification-first oversight) · Anthropic's non-weakening rule ([SOURCES.md #2](../../research/SOURCES.md)).
