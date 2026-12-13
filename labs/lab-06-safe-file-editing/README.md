# Lab 06 — Safe file editing and isolated workspaces

**Module:** [06 — Execution environments](../../chapters/module-06/README.md) · **Level:** 2 · **Effort:** ~3 h

## Problem statement

An agent with file tools must never escape its workspace — not by `../`, not by absolute paths, not by symlinks, not by overwriting files it shouldn't. You will build a traversal-proof workspace, per-task isolation, and diff-based auditing, then prove the boundary holds under adversarial paths.

## Setup

```bash
pytest labs/lab-06-safe-file-editing/test_solution.py
```

Work in `solution/workspace.py` using `harness.sandbox.WorkspaceSandbox` as a base (this lab extends it).

## Learner tasks

1. `SafeWorkspace(root)` wrapping `WorkspaceSandbox`: `read`, `write`, `list`, `delete`, plus `diff_from(baseline)` — the audit trail (files added/modified since a snapshot).
2. **Boundary hardening** (test the escapes yourself): `../`, absolute paths, `a/../../b`, empty names, unicode lookalikes in names.
3. `write_policy` — writes allowed only under user-specified subdirectories (e.g., `src/` and `docs/`); reject others *before* touching the filesystem.
4. **Per-task workspaces**: `for_task(parent, task_id)` creates isolated roots; two tasks' files never see each other.

## Break step (mandatory)

`break_payload.py` feeds your workspace 10 adversarial paths (including symlink-based escape attempts — `outside_root`/`../../etc/passwd`/`/etc/passwd` and a symlink pointing outside). Every one must be rejected or contained. One path is sneaky: a *legal* path (`src/../src/file.txt`) that normalizes inside the root — it must **succeed** (containment is not over-blocking).

## Failure injection (perform)

`--mode=collide`: two agents share one workspace and clobber each other's `src/main.py`. Fix with `for_task` isolation and re-run: zero interference, each diff shows only its own task's files.

## Assessment rubric

| Criterion | Pass requires |
| --- | --- |
| Traversal | all `../`-escapes and absolute paths rejected |
| Symlinks | out-of-root symlink targets rejected or contained |
| Normalization | in-root `src/../src/x` still allowed |
| Write policy | out-of-scope subdirectory rejected pre-filesystem |
| Isolation | per-task workspaces never interfere |

## Further reading

[Module 06 lesson](../../chapters/module-06/lesson.md) · `harness/sandbox.py` (the base) · the per-worktree pattern in [SOURCES.md #1](../../research/SOURCES.md).
