# Architecture

How the Harness Engineering repository and MiniHarness are built. Companion: [PHILOSOPHY.md](PHILOSOPHY.md) (why) and [QUALITY-STANDARDS.md](QUALITY-STANDARDS.md) (rules).

## Repository layers

```mermaid
flowchart TB
    subgraph Content
        CH[chapters/ 15 modules]
        PA[paths/ role routes]
        CS[case-studies/ architecture studies]
        RS[research/ evidence base]
        IN[interviews/ + flashcards/]
    end
    subgraph Code
        HA[harness/ MiniHarness runtime]
        LA[labs/ 16 labs + solutions]
        CP[capstones/ 3 projects]
        BE[experiments/ Same Model, Different Harness]
    end
    subgraph Infrastructure
        SC[scripts/collectors/ data pipeline]
        CI[tests/ + .github/workflows]
        WEB[website/ static site]
    end
    HA --> LA
    HA --> CP
    HA --> BE
    RS --> CH
    RS --> CS
    HA -.demo traces.-> WEB
    SC --> RS
    CI --> HA & LA & CP & WEB
```

Content teaches, code demonstrates, infrastructure verifies. Every layer cross-links through the content registry (`data/curriculum.json`), so the website, roadmap and progress tracker never hold conflicting copies of module metadata.

## MiniHarness component map

MiniHarness is the reference runtime. Standard library only; every component is a small, separately-testable module (target: ≤200 lines each). The learner meets them in the same order the curriculum introduces them.

```mermaid
flowchart LR
    subgraph Loop
        A[agent.py + results.py<br/>execution loop, run result]
        AC[calls.py<br/>one tool call through every gate]
    end
    subgraph Model layer
        B[providers.py<br/>interface + deterministic mock]
    end
    subgraph Tools
        C[tools.py<br/>registry + typed schemas]
        D[permissions.py<br/>policy + approval gates]
    end
    subgraph Context
        E[context.py<br/>budgets + compaction]
    end
    subgraph State
        F[state.py<br/>store]
        G[checkpoints.py<br/>durable snapshots]
        R[recovery.py + resume.py<br/>state from the log, resume]
    end
    subgraph Execution
        H[sandbox.py<br/>workspace isolation]
        I[planner.py / executor.py]
        J[retry.py + timeouts.py<br/>backoff + what a timeout can stop]
    end
    subgraph Trust
        K[verify.py<br/>acceptance checks]
    end
    subgraph Observability
        L[events.py<br/>structured event log]
        M[accounting.py<br/>tokens + cost]
        N[replay.py]
    end
    A --> B
    A --> AC
    AC --> C
    C --> D
    C --> H
    AC --> J
    AC --> R
    A --> E
    A --> F
    F --> G
    G --> R
    I --> J
    A --> K
    A --> L
    L --> M
    L --> N
    L --> R
```

**Data flow per turn:** context assembly → model call (provider) → response parse → tool call through its gates (repeat guard → permission check → schema validation → per-call timeout with retry) → observation → state append → event record → verify (on stop) → budget check. A call that timed out without being idempotent has an unknown outcome: it is refused until someone settles it, and that refusal is derived from the event log, so it survives a checkpoint.

### Design rules

1. **Pluggable everything.** Providers, tools, policies, verifiers are registered, not hard-coded. A lab swaps one component and leaves the rest.
2. **Deterministic mock first.** `MockModel` replays a scripted sequence of responses — same input, same output, forever. Hosted providers implement the same `ModelProvider` interface in `providers.py`, gated behind explicit instantiation.
3. **Deny-by-default permissions.** A tool call without an allow rule is refused. The approval interface is how humans open gates, not a TODO.
4. **Events as the source of truth.** Everything the agent does is appended to an event log (JSONL); state, traces, replay and evaluation all derive from it.
5. **Sandbox honesty.** `sandbox.py` isolates workspace file operations for teaching. Its docstring and Module 06 both say plainly: this is not an OS security boundary.
6. **No network in the core.** Zero-socket guarantee for the offline mode; CI enforces it by running the suite with network blocked.

### Module inventory

| File | Component | Lesson |
| --- | --- | --- |
| `providers.py` | Model provider interface + mock + hosted adapters | M02 |
| `agent.py` | Execution loop, budgets, termination | M02 |
| `results.py` | Run result: how the run stopped, calls, duplicate and unknown-outcome counts | M02 |
| `calls.py` | One tool call through every gate (repeat guard, policy, schema, timeout, retry, event) | M02, M08 |
| `context.py` | Context manager: budgets, compaction, priorities | M03 |
| `spec.py` | Task specification + acceptance criteria | M03 |
| `tools.py` | Tool registry, typed schemas, normalization | M04 |
| `retry.py` | Retry with backoff, tied to idempotency; unknown outcome after a timeout | M02, M07 |
| `timeouts.py` | Cooperative deadline, thread abandon, process kill, async cancellation | M07 |
| `state.py` | State store (event-sourced) | M05 |
| `checkpoints.py` | Snapshot/resume | M05 |
| `recovery.py` | Recovery state derived from the event log (pending, completed, refused calls) | M05 |
| `resume.py` | Resume with the task spec, its budgets and its side-effect guards | M05 |
| `sandbox.py` | Workspace isolation adapter | M06 |
| `planner.py`, `executor.py` | Decomposition and controlled execution | M07 |
| `permissions.py` | Policy + approval gates | M08 |
| `verify.py` | Deterministic verification engine | M09 |
| `events.py` | Structured event recorder | M10 |
| `accounting.py` | Token/cost accounting | M12 |
| `inventory.py` | Long-running task inventory | M13 |
| `evalrun.py` | Evaluation runner (regression comparisons) | M14 |
| `replay.py` | Trace replay | M10 |
| `cli.py` | Command line entry (`demo`, `run`, `replay`, `eval`) | all |

## Website architecture

Zero-build static site (`website/`): shared CSS + JS, one HTML page per section, a generated JSON search index, client-side theme toggle (no cookies, `localStorage` only), local progress tracking, quizzes/flashcards in vanilla JS, and a deterministic agent-loop simulator (hand-modeled, never executes user code). Decision rationale in [DECISIONS.md](DECISIONS.md) (ADR-007).

## Testing pyramid

1. **Unit** — each component in isolation (mock model).
2. **Integration** — full agent runs on scripted traces; replay equality checks.
3. **Fault-injection** — labs' break steps as repeatable tests (crash mid-run, resume; kill tool mid-call, retry).
4. **Data quality** — registry validation, link checks, curriculum metadata consistency.
5. **Experiments** — benchmark runners with committed raw + processed results.
