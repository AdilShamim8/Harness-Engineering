# Roadmap

Harness Engineering develops in two dimensions: the **learner's path** (what to study, in what order) and the **project's path** (which release gates the repository itself must pass). Both are tracked here.

## The learner roadmap

Four levels, fifteen modules. Each module lists its core question — the thing you should be able to answer when you finish.

### Level 1 — Foundations

| Module | Title | Core question | Effort |
| --- | --- | --- | --- |
| [01](chapters/module-01) | Harness engineering fundamentals | What is the difference between a model, an agent and a harness — and why do strong models still fail? | ~4 h |
| [02](chapters/module-02) | Agent loops and lifecycle | How does a turn actually work — model call, tool call, observation, termination — and what can go wrong? | ~5 h |
| [03](chapters/module-03) | Specifications and context | How do AGENTS.md, task specs, context budgets, retrieval and compaction keep an agent on track? | ~5 h |

### Level 2 — Core engineering

| Module | Title | Core question | Effort |
| --- | --- | --- | --- |
| [04](chapters/module-04) | Tools, MCP and skills | How do typed tool schemas, validation, permissions and MCP make model actions safe and debuggable? | ~6 h |
| [05](chapters/module-05) | State and memory | How do checkpoints, event sourcing and session handoffs let an agent survive interruption? | ~6 h |
| [06](chapters/module-06) | Execution environments | Why is a subprocess not a sandbox — and what real isolation looks like (containers, quotas, network policy)? | ~5 h |
| [07](chapters/module-07) | Planning and orchestration | How do planners, executors, retries, idempotency and dependency graphs turn a loop into a workflow? | ~6 h |

### Level 3 — Production engineering

| Module | Title | Core question | Effort |
| --- | --- | --- | --- |
| [08](chapters/module-08) | Security and governance | How do prompt injection, untrusted tool output and over-privileged tools break agents — and how do you defend? | ~6 h |
| [09](chapters/module-09) | Evaluation and verification | How do you prove an agent works — deterministic checks, LLM judges, benchmark design, leakage? | ~6 h |
| [10](chapters/module-10) | Observability and debugging | How do traces, metrics, token accounting and replay make agent failures diagnosable? | ~5 h |
| [11](chapters/module-11) | Distributed and multi-agent systems | What changes when several agents share state — concurrency, handoffs, deadlocks, ownership? | ~6 h |

### Level 4 — Advanced engineering

| Module | Title | Core question | Effort |
| --- | --- | --- | --- |
| [12](chapters/module-12) | Performance and economics | How do you measure and optimize cost per successful task, latency and token budgets? | ~5 h |
| [13](chapters/module-13) | Long-running agents | How do initializer agents, task inventories and session routines sustain work across days? | ~5 h |
| [14](chapters/module-14) | Research and harness optimization | What does the research say about ablations, automated harness search and overfitting? | ~6 h |
| [15](chapters/module-15) | Production capstones and career | Can you build and defend a complete, tested harness — and explain every decision? | ~20 h |

Level effort totals: L1 ≈ 14 h · L2 ≈ 23 h · L3 ≈ 23 h · L4 ≈ 36 h · **full curriculum ≈ 96 h**. All estimates assume you run the labs, not just read.

### Role-based paths and schedules

See [paths/](paths/) for five role-specific routes (beginner, backend engineer, AI/ML engineer, forward-deployed engineer, research-oriented) and 30/60/90-day schedules.

## The project roadmap (release gates)

The repository itself is developed like a harness: instructions (docs), constraints (quality standards), verification (CI), feedback (tests), recovery (execution plan). A release is only marked complete when its acceptance criteria pass — never before.

| Release | Scope | Status |
| --- | --- | --- |
| **v0.1 — Verified foundations** | README, research registry, roadmap, Level 1 lessons, working offline MiniHarness, initial labs, tests, deployable website | ✅ complete |
| **v0.2 — Core engineering** | Tool execution, state, sandbox adapters, permissions, orchestration, observability, expanded curriculum (Levels 2–3) | ✅ complete |
| **v0.3 — Research laboratory** | Benchmark adapters, dataset catalog, reproducible experiments, ablations, verified result reporting | ✅ complete |
| **v0.4 — Career preparation** | Interview bank, coding challenges, architecture cases, flashcards, mock interviews | ✅ complete |
| **v1.0 — Complete learning ecosystem** | All modules, three capstones, polished website, documented limitations, verified quality gates | 🔶 in progress |

Status legend: ✅ acceptance criteria met · 🔶 partially met · ⬜ not started. Detailed per-item completion state lives in [PROGRESS.md](PROGRESS.md); the change log in [CHANGELOG.md](CHANGELOG.md); decision rationale in [docs/DECISIONS.md](docs/DECISIONS.md).

## Non-goals

To stay trustworthy and maintainable, this repository deliberately does **not**:

- provide a hosted leaderboard of third-party benchmark scores (we run and report our own controlled experiments instead, with all limitations stated);
- redistribute third-party datasets, articles or proprietary interview material — we record metadata, summaries and permitted excerpts only;
- require any paid API, GPU or subscription for the core curriculum;
- present synthetic or mock results as real-world performance.
