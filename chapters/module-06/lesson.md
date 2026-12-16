# Lesson — Execution environments

## 1. A practical problem

A team runs an agent with an "execute Python" tool to let it analyze data. They "sandbox" it by spawning `subprocess.run([sys.executable, "script.py"])`. In week two, the agent — following a prompt-injected instruction in a CSV cell — writes a script that reads the deployment credentials from `~/.aws/credentials` and POSTs them to a URL.

The postmortem's key line: *"The sandbox did not hold because it was never a sandbox."* A subprocess is a *code organization* tool, not a boundary. The child process inherits the user, the filesystem, the network and the environment variables of its parent. This module is about what actually constitutes a boundary — and how to pick one honestly.

> ⚠️ MiniHarness's own `WorkspaceSandbox` is deliberately honest about this: it confines *file operations through its API* (path-traversal-proof), and its docstring says plainly that it is not an OS security boundary. The example below proves why that disclaimer matters.

## 2. Learning objectives and prerequisites

See the [module README](README.md). You need Module 05 (state survives process death) — this module is about controlling what the process can touch.

## 3. Predict before you read

> **Prediction:** Which of these actually stop a child process from reading `/home/user/.ssh/id_rsa`? (a) running it via `subprocess`, (b) `chmod 000` on the script, (c) Linux user namespaces with an overlay filesystem, (d) setting `env={}` in the subprocess call, (e) a container with `--network none` and a bind-mounted workspace. Write your answers; check §4.2.

## 4. First-principles explanation

### 4.1 What "isolation" must bound

An executing program can touch: **CPU/memory** (DoS the host), **filesystem** (read secrets, write persistence), **network** (exfiltrate, attack others), **processes** (kill, ptrace), **kernel** (bugs → escapes). A real sandbox is a claim about *which of these are bounded and by what mechanism*. Isolation is a list, not a vibe.

Name the union once, because security people do: the **action surface** — every way the agent can affect the world — is the *combination* of the tool allowlist, the sandbox that executes tool effects, and the resource budgets that cap each class of touch. The three parts bound the *same* surface and only make sense designed together:

```mermaid
flowchart TB
    A["Action surface (the whole blast radius)"] --> T["Tool allowlist<br/>which verbs exist"]
    A --> S["Sandbox / workspace<br/>which objects are reachable"]
    A --> R["Resource budgets<br/>how much: CPU, mem, time, tokens"]
    T -. "what tools may reference" .-> S
    S -. "what tools may consume" .-> R
```

- The **tool allowlist** says which *verbs* exist (write_file, not shell).
- The **sandbox/workspace** says which *nouns* those verbs can touch (this directory, not ~/.aws).
- The **budgets** say how much of each resource an action may consume (file-size caps, wall-clock, per-call timeouts).

A allowlist without a workspace lets `write_file` target `/etc`; a workspace without budgets admits the 10-GB fill and the infinite loop. The module's own ladder (§4.3) is really climbing the *noun* axis; permissions (Module 08) climb the *verb* axis; budgets (Module 02/12) the *quantity* axis — one surface, three axes, designed as one unit. The harness-engineering literature's "action surface: tools, sandboxes, and capability scoping" (O'Reilly Harness Engineering, Ch 6 title — verified from the public TOC) is this same union.

### 4.2 The §3 answer

Only **(c)** and the filesystem+network parts of **(e)** bound the read:

- (a) `subprocess` — bounds nothing. Same user, same kernel view, same network.
- (b) `chmod 000` on the *script* — irrelevant; the *target file's* permissions matter, and the child runs as a user who can read their own SSH key.
- (c) **User namespaces + overlay filesystem** — the child's `/home/user` is a mount, not your `/home/user`; the real one is not visible at all. This is the mechanism (containers, `bwrap`).
- (d) `env={}` — removes inherited *environment variables* (some secrets!) but not files or network. Worth doing, insufficient alone.
- (e) **Container, `--network none`, bind-mounted workspace** — network exfiltration is structurally impossible; the filesystem outside the bind mount is the container image, not your host; the mount is the only shared surface. (Container *escape* via kernel bugs remains a residual risk — hence gVisor/Firecracker for hostile multi-tenant workloads.)

### 4.3 The isolation ladder

| Level | Mechanism | Stops | Doesn't stop | Cost |
| --- | --- | --- | --- | --- |
| 0 | Same process (function call) | nothing | everything | free |
| 1 | Subprocess | crashes | fs/network/processes | trivial |
| 2 | Subprocess + dropped env + cwd jail + ulimits | env-var leaks, casual DoS, accidents | deliberate reads, network | low |
| 3 | Container (namespaces, seccomp, capped CPU/mem, no network) | fs, network, process, resource | kernel exploits (image escapes) | medium |
| 4 | MicroVM / gVisor per task | kernel attack surface too | supply chain (image, deps) | high |
| 5 | Disposable machine + egress proxy + audit | nearly all | determined insider threat | highest |

Match level to threat model: a teaching lab on your laptop needs level 2; an internet-exposed agent executing model-generated code needs level 4. Mismatch in *both* directions is a failure — over-isolation that makes tasks impossible produces agents that fail legitimately (the agent cannot test its code without network), and humans then turn isolation off. Design the egress policy, don't just block: an allowlist proxy (package index, task-approved hosts) preserves function.

### 4.4 Filesystem boundaries and worktrees

Coding agents need to *write code and run tests* — the most common isolation design:

- **Workspace root**: all writes confined to a per-task directory (MiniHarness's sandbox API enforces traversal-proof resolution — a *policy* boundary, safe only because the tools cannot express paths outside it).

MiniHarness's `WorkspaceSandbox` makes that directory well-behaved, which is worth having for its own sake — and adds nothing to isolation:

- **Writes are atomic.** The content goes to a temporary file beside the target, which then replaces it in one step. A reader never sees a half-written file, and a write that fails or is interrupted leaves the previous content in place, so verification never judges a half-finished file.
- **Symbolic links are refused, not followed.** A link placed in the workspace is not listed as a workspace file and cannot be read, written or deleted through the API — even when it points back into the workspace, so every entry is a regular file the tools put there.
- **Size is bounded.** A file over one million bytes cannot be written or read into the context, and the workspace as a whole is capped at ten million bytes (both limits are constructor arguments).
- **Cleanup removes only what the sandbox created.** `destroy()` keeps a directory that existed before the sandbox was built on it — a learner's project folder — unless the caller passes `force=True`. A sandbox that made its own temporary directory removes it on `destroy()`, when the object is garbage-collected, and at interpreter exit.

None of that stops the process itself: every guarantee above is about what the *file tools* can do. For a boundary, MiniHarness has a second workspace with the same four operations, `ContainerWorkspace` in `harness/container.py`. Each operation runs in a fresh container with no network, a read-only root filesystem, all capabilities dropped, a memory cap and only the workspace mounted; the same sandbox code runs inside it, so the rules above are identical. It is a thin adapter — exactly as strong as those container flags — and slow, because each operation starts a container. In this repository its command line and result handling are tested with a recorded runner; a run against a real container runtime is `NOT RUN` in CI, which has none, and runs only when `MINIHARNESS_CONTAINER_TEST=1` is set on a machine that does.
- **Git worktrees**: one worktree per agent task — parallel agents cannot stomp each other's checkout; clean state per task; `git diff` is the audit trail. The OpenAI essay describes per-worktree bootable apps for exactly this ([SOURCES.md #1](../../research/SOURCES.md)).
- **Copy-on-write or ephemeral**: throwaway containers per run make "reset to clean" a one-liner.

### 4.5 Reproducible setups

An execution environment is part of your experiment's method (Module 14 will demand it): pinned dependencies, lockfiles, the same image hash, `--network none` by default, environment variables allowlisted, and a recorded hash of all of it. "Works on my agent machine" is not reproducibility.

## 5. Architecture diagram

```mermaid
flowchart TD
    A[agent tool call] --> G{tool gateway}
    G -->|policy allows| E[execution environment]
    subgraph E[Execution environment - the real boundary]
        W[workspace bind mount<br/>per task / worktree]
        Q[resource quotas<br/>cpu, mem, time]
        N[network policy<br/>default deny + allowlist]
        S[seccomp / syscall filter]
    end
    E -->|observations only| C[agent context]
    E -.secrets never mounted.-> X[/host fs/]
```

## 6. Minimal runnable example

`examples/run_example.py` demonstrates, **harmlessly and locally**, why level-1 isolation is not isolation:

1. MiniHarness's `WorkspaceSandbox` *correctly* blocks a path-traversal write *through its API* — the policy boundary holds.
2. The same "sandboxed" workspace plus a plain `subprocess.run(["python", "-c", "..."])` reads a file *outside* the workspace (a decoy `secret.txt` the script creates in your temp dir) — the process boundary never existed.

It reads only a file it creates itself; nothing touches your real files. The point is the mechanism, not the payload.

```bash
python chapters/module-06/examples/run_example.py
```

## 7. Realistic industry application

- **OpenAI Codex**: sandboxed cloud environments; per-worktree bootable apps; ephemerality and reset are product features ([SOURCES.md #1, #6](../../research/SOURCES.md)).
- **SWE-bench evaluation harness**: each task runs in a Docker container with a prepared repo checkout and failing tests — reproducible environments *are* the benchmark's validity.
- **Terminal-Bench / Harbor**: terminal agents execute in isolated containers by definition; Harbor exists to standardize that environment ([datasets/](../../datasets/)).
- **OpenHands**: containerized runtime per session with a browser + shell sandbox.

## 8. Failure scenario (watch it happen)

The example's part 2 is the real-world story compressed: a "sandbox" (a folder!) plus arbitrary code execution equals reading the parent's filesystem. The mapping to production: replace `secret.txt` with `~/.aws/credentials`, the subprocess with the agent's "run the analysis" tool, the injected instruction with a prompt-injected CSV cell — and you have the industry's most common agent breach. Every element except the payload is in the example.

## 9. Debugging and recovery exercise

An agent task failed with `mount: permission denied` during setup. The team's fix: "run the agent container as root." Evaluate the fix.

<details><summary>Check your answer</summary>

Wrong direction: root-in-container widens the blast radius (more capabilities, more of the host fs writable if mounts go wrong). The correct move is to give the *setup step* the minimal escalation it needs (a privileged init container or a host-side provisioner), then run the task unprivileged. Isolation bugs should shrink privileges, never grow them.
</details>

## 10. Trade-offs and alternatives

| Decision | Upside | Cost |
| --- | --- | --- |
| Container per task | Real fs/network isolation; disposable | Startup overhead; image storage; orchestration |
| One long-lived container | Warm starts; state reuse | Cross-task contamination; blast radius accumulates |
| Network fully blocked | Exfiltration structurally impossible | Tasks needing packages/APIs fail → users bypass the sandbox |
| Allowlist egress proxy | Function *and* safety | Proxy to maintain; policy work per task family |
| gVisor/Firecracker microVMs | Kernel surface removed | Latency; infra complexity |
| Level 2 (subprocess hygiene) for teaching | Zero infra | Never ship as a security boundary — say so (we do) |

## 11. Security considerations

This module *is* a security consideration; the checklist form:

1. Default-deny network; egress by allowlist; log every allowed flow.
2. No host secrets in mounts or env; inject task-scoped credentials at need, revoked after.
3. Resource quotas always (CPU, memory, wall time) — DoS is a security failure too.
4. Fresh environment per task; never reuse a polluted one.
5. Audit what crossed the boundary (observations out, writes inside the mount).
6. Container escapes exist: for hostile multi-tenant workloads use microVMs; patch fast; track CVEs for your runtime.

## 12. Common mistakes

1. Calling a subprocess a sandbox (the whole module).
2. Blocking network so hard that tasks fail — then humans disable the sandbox entirely.
3. Mounting the host repo *and* the SSH keys into the container "for convenience."
4. Shared long-lived containers accumulating state across tasks.
5. Image pins that float ("latest") — irreproducible environments, invisible supply-chain drift.
6. Testing isolation in staging with benign payloads, then meeting the adversarial payload in production.
7. Reading a workspace's tidy behavior (atomic writes, path checks) as isolation. Those properties make the *tools* predictable; they say nothing about what the process running the tools can reach.

## 13. Interview questions

[interview-prep.md](interview-prep.md).

## 14. Active recall and practice quiz

[quiz.md](quiz.md).

## 15. References

Code: [`harness/sandbox.py`](../../harness/sandbox.py) (policy boundary, honestly labeled), [`harness/container.py`](../../harness/container.py) (the same file operations inside a container). Case studies: [Codex](../../case-studies/openai-codex.md) (per-worktree apps, sandboxed runs), [OpenHands](../../case-studies/openhands.md) (containerized runtime). Primary: [SOURCES.md #1](../../research/SOURCES.md). Benchmarks: [SWE-bench](../../datasets/swe-bench.md), [Terminal-Bench](../../datasets/terminal-bench.md) — container-per-task as method.

## 16. Completion criteria

- [ ] Listed what a real isolation claim must bound (fs, network, processes, resources, kernel) and the mechanism for each
- [ ] Ran the example and explained why part 2's read succeeded despite the workspace sandbox
- [ ] Chose an isolation level for two scenarios (teaching lab; internet-exposed agent) with justification
- [ ] Answered §3 correctly
- [ ] Scored ≥ 8/10 on the quiz
