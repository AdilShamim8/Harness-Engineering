# Glossary

Working definitions for harness engineering. Where a term originates from a specific public source, the entry links to it in [research/SOURCES.md](research/SOURCES.md). Terms are alphabetical.

**Agent** — A system that pursues a goal by taking actions in an environment. In practice: a model plus a harness, looping until termination. (See [Agent = Model + Harness](https://martinfowler.com/articles/harness-engineering.html).)

**Agent control plane** — The infrastructure that schedules, monitors, governs and recovers agent executions across a fleet, analogous to a Kubernetes control plane for containers.

**Agent loop (agentic loop)** — The core cycle: build context → call model → parse tool calls → execute tools → append observations → repeat until a stop condition or budget is exhausted.

**Agent runtime** — The executing environment of a harness: the process (or set of processes) that hosts the agent loop, tools, state and policies while an agent works.

**AGENTS.md** — A repository instruction file that tells coding agents how to operate in that codebase: conventions, commands, constraints, navigation. Best kept as a concise map, not an encyclopedia (per OpenAI's harness engineering essay).

**Approval gate** — A checkpoint where a harness pauses execution and requires human (or policy) approval before a sensitive action proceeds — e.g., before writing outside a workspace, or spending above a quota.

**Ashby's Law** — "A regulator must have at least as much variety as the system it regulates." Cited in harness discussions to explain why harnesses need diverse checks (types, tests, linters, judges) rather than one silver bullet.

**Ablation study** — An experiment that removes or adds exactly one harness component at a time to measure that component's isolated effect. The methodology behind [experiments/](experiments/).

**Benchmark** — A fixed, versioned set of tasks with a scoring procedure for comparing agents or harnesses. Distinct from an *evaluation*, which may be internal and task-specific.

**Benchmark contamination (leakage)** — Test material leaking into training data or prompts, inflating scores. Harness work guards against it by keeping dev and held-out sets separate.

**Checkpoint** — A durable snapshot of agent state (context, memory, pending steps) from which execution can resume after interruption.

**Compaction** — Summarizing or pruning context to fit a window while keeping the information that matters — a core technique for long tasks.

**Context budget** — The token (or item) allowance for each context region (instructions, history, tool results, scratch space). Budgets make context decisions explicit instead of accidental.

**Context engineering** — The discipline of designing what the model sees on each call. A sub-discipline of harness engineering, focused on context rather than tools, state or verification.

**Deterministic (mode)** — Same inputs → same outputs, every run. MiniHarness's mock model makes entire agent traces reproducible, which makes harness behavior testable.

**Deterministic check** — Verification whose result never varies: tests, linters, type checkers, schema validation. Contrasted with *inferential* checks (LLM judges).

**Event sourcing** — Storing state as an append-only sequence of events; current state is derived by replay. Used in harnesses to make agent work auditable and replayable.

**Evidence type** — Label in our source registry classifying how a claim is supported: primary-source, official documentation, measured result, expert essay, or community practice.

**Feedforward / feedback controls** — Böckeler's split of harness mechanisms: *guides* steer the agent before it acts (specs, linters as prompts); *sensors* observe results after it acts (tests, judges, drift scans).

**Fresh session** — An agent session that starts with no in-memory knowledge of previous sessions; the reason long-running agents need explicit state on disk.

**Harness** — Everything in an agent except the model: the loop, tools, context management, state, security boundaries, verification, observability. "The harness is the part you engineer when the model is given." (Agent = Model + Harness.)

**Harness engineering** — The engineering discipline of designing, building, measuring and evolving harnesses so agent work becomes reliable, safe and observable.

**Harness optimization** — Systematically improving harness components (prompts, tools, retrieval, policies) — including automated search over harness configurations. An active research area.

**Human escalation** — Routing a decision to a person when policy, confidence or stakes require it. The deliberate opposite of full autonomy.

**Idempotency** — An operation that produces the same effect when executed more than once. Critical for safe retries in agent tool calls.

**Initializer agent** — Anthropic's pattern: a dedicated first session that sets up the environment, initial state, feature inventory and progress records that later sessions consume.

**Instruction hierarchy** — The precedence order among system instructions, repo files (AGENTS.md), task specs and untrusted content (tool output, files). Untrusted content must never override trusted instructions.

**LLM judge** — A model used to grade outputs or behavior. Inferential, non-deterministic, needs calibration; a sensor, not a source of truth.

**Least privilege** — Granting an agent (or tool) only the permissions its task requires — read-only where read-only suffices, network blocked unless needed.

**Long-running agent** — An agent expected to work across many sessions or hours-to-days, with persistence, recovery and progress accounting rather than single-shot execution.

**Memory (persistent)** — Information that survives beyond a session: files, databases, vector stores. Contrast with *short-term state* (in-context history).

**MCP (Model Context Protocol)** — An open protocol for connecting models/agents to external tools and data sources through standardized clients and servers.

**Observation** — The result of a tool execution, returned into the agent's context after a tool call. The "O" in the reason-act-observe cycle.

**Observability** — The ability to answer questions about a running system from its outputs. For agents: structured logs, traces, token accounting, replay.

**Pass rate / pass@k** — Fraction of tasks solved; pass@k = probability at least one of k independent attempts succeeds. Standard reporting vocabulary for agent benchmarks.

**Permission policy** — The rule set deciding which tool calls are allowed, denied, or require approval. Enforced *before* execution, not after.

**Planner–executor architecture** — Splitting "decide what to do" (planner) from "do it" (executor) so each can be tested, retried and improved independently.

**Premature victory** — Anthropic's term for an agent declaring a task complete based on superficial checks. Countered by mandatory verification against acceptance criteria.

**Progressive disclosure** — Revealing detail only when needed: a top-level map (AGENTS.md) plus focused docs, instead of dumping everything into context.

**Prompt engineering** — Designing single prompts for quality. Predates and is subsumed by context and harness engineering; it addresses one input, not the surrounding system.

**Prompt injection** — Attack where untrusted text (tool output, web pages, files) carries instructions that hijack the agent. Defenses: instruction hierarchy, sanitization, least privilege, approval gates.

**Rate limiting** — Bound on request frequency toward an API. Collector pipelines implement it to be polite and to survive secondary limits.

**Replay** — Re-executing or re-rendering a recorded event sequence to debug or verify agent behavior without calling the model again.

**Resumability** — The property that an interrupted agent can continue from its last checkpoint rather than restarting — a first-class requirement in MiniHarness.

**Sandbox** — An isolation boundary limiting what executed code can touch: separate filesystem root, restricted network, resource quotas, and (on real systems) OS-level mechanisms (namespaces, seccomp) — not merely a Python subprocess.

**Schema validation** — Checking tool inputs/outputs against declared types and shapes before they enter context or take effect. Catches model mistakes deterministically.

**Session handoff** — Persisting enough state at session end (task inventory, progress notes, next step) for a fresh session to continue productively.

**Structured output** — Forcing model responses into a machine-checkable format (JSON, typed objects), enabling deterministic parsing and validation.

**System prompt** — The base instruction layer of every call. Trusted content, unlike tool output; sits at the top of the instruction hierarchy.

**Task inventory** — A durable, structured list of remaining work (Anthropic's feature-list pattern: JSON entries with pass/fail status) that long-running agents update as they go.

**Threat model** — A systematic enumeration of what an attacker could do (prompt injection, tool abuse, data exfiltration) and which mitigations address each.

**Token accounting** — Tracking tokens consumed per step, task and session; the input to cost-per-successful-task optimization.

**Tool registry** — The catalog of tools available to an agent, with names, schemas, permissions and handlers. Central to MiniHarness's design.

**Trace** — The ordered record of an execution: every model call, tool call, observation and decision point, with metadata.

**Trajectory** — The full sequence of an agent's actions on a task; the unit of analysis for debugging, evaluation and replay.

**Untrusted content** — Any data the model reads that could contain adversarial instructions: web pages, issue text, tool outputs, repository files. Marked, sanitized and kept below the instruction hierarchy.

**Verification engine** — The subsystem that checks whether work met acceptance criteria before the agent (or a human) accepts it.

**Zero-shot / one-shot** — Doing a task with no (or one) in-context example. Harnesses reduce reliance on few-shot examples by providing tools and retrieval instead.
