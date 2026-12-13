# Long-running patterns — cheatsheet

**Initializer delivers:** init.sh · guarded JSON inventory (all failing) · progress record · first commit.

**Session routine:** ground truth first (git/progress) -> pick ONE item -> smoke test -> implement+verify -> guarded update (false→true only) -> clean-state commit.

**Guards:** passed is final; no deletes; no adds without process; criteria in code, not context.

**Done means:** inventory 100% via verification + full suite green from clean checkout + log reconciled with git.

**OpenAI variant:** long single session + per-worktree bootable apps + agent-queried observability + GC agents.
