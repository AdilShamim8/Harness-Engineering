# OpenHands — architecture study

Open-source autonomous software engineer; repository [OpenHands/OpenHands](https://github.com/OpenHands/OpenHands) (observed 2026-12-13: ~95k stars, MIT; renamed from All-Hands-AI/OpenHands).

## Problem being solved
An event-driven agent platform: code, browse, and run in one supervised runtime.

## Harness lens
- **Loop**: event-stream architecture (observation/action events) — the event log as the spine, matching our ADR-003.
- **Tools**: runtime with code execution, browser, and file operations behind a sandboxed container per session.
- **Permissions**: sandbox isolation by default; user-configurable confirmation levels.
- **State**: session-scoped runtime state; resumability via stored events.
- **Verification**: delegated to task-level evaluation (benchmark-friendly).

## Trade-offs
Containerized runtime buys isolation at the cost of setup weight; event-stream design trades some latency for full auditability.

## What we borrow
Container-per-session isolation (Module 06) and event-stream as ground truth (Module 10).
