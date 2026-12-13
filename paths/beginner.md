# Beginner path — from zero to first working agent

**Who this is for:** You can read Python at a basic level and want to understand how AI agents actually work — enough to build one, break it, and make it reliable. No ML background assumed.

**Time estimate:** ~26 hours over 4–6 weeks (all estimates assume you run the labs, not just read).

## The route

| Order | Module | Why here | Effort |
| --- | --- | --- | --- |
| 1 | [Module 01 — Fundamentals](../chapters/module-01/README.md) | The vocabulary and the big idea: Agent = Model + Harness | 4 h |
| 2 | [Module 02 — Agent loops](../chapters/module-02/README.md) | Build the loop yourself in Lab 01 — the single most important hands-on step | 5 h |
| 3 | [Module 03 — Specs and context](../chapters/module-03/README.md) | Learn to give an agent what it needs (and nothing else) | 5 h |
| 4 | [Module 04 — Tools, MCP and skills](../chapters/module-04/README.md) | Typed tools are where reliability starts | 6 h |
| 5 | [Module 05 — State and memory](../chapters/module-05/README.md) | Survive interruption; understand checkpoints | 6 h |

Then: any Level 3 module that matches your interest (we recommend [09 — Evaluation](../chapters/module-09/README.md) next — it changes how you see everything else).

## Milestones

- [ ] Ran `python -m harness.cli demo` and explained every event in the trace
- [ ] Built the agent loop yourself ([Lab 01](../labs/lab-01-minimal-agent-loop/README.md)), including the break step
- [ ] Wrote a task spec with artifact criteria that caught a lying agent
- [ ] Completed a crash-and-resume cycle in Lab 05
- [ ] Can explain "the harness is the part you engineer" to a friend without notes

## What to skip on the first pass

Module 11 (multi-agent), 12 (economics), 14 (research methods) — they pay off after the foundations are solid. Come back via a [schedule](30-day-schedule.md).
