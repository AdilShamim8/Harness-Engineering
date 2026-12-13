# Aider — architecture study

AI pair programming in the terminal; repository [Aider-AI/aider](https://github.com/Aider-AI/aider) (observed 2026-12-13: ~50k stars, Apache-2.0).

## Problem being solved
Tight, git-native editing loops with a human in the conversation.

## Harness lens
- **Loop**: conversational edit loop; human is the approval gate on every change.
- **Tools**: structured edit formats (diff/whole-file "edit formats") — typed tooling for edits before it was fashionable; repo-map for context (a retrieval system).
- **Permissions**: git itself is the audit/rollback boundary — every change a reviewable commit.
- **Context**: repo map with token budgeting (explicit context economics).
- **State**: git history as the durable record; /undo as recovery.

## Trade-offs
Human-in-loop limits autonomy but keeps blast radius tiny; edit-format research shows format choice materially affects reliability.

## What we borrow
Git as the audit trail (Module 06 worktrees); explicit context budgeting (Module 03).
