# Module 06 quiz — active recall

**Q1.** What five things must a real isolation claim bound, and by what mechanisms?

<details><summary>Answer</summary>

CPU/memory (quotas — DoS), filesystem (mounts/namespaces), network (default-deny + allowlist), processes (pid namespaces), kernel (seccomp/microVMs). Isolation is a list of bounded things, not a vibe.
</details>

**Q2.** What exactly does a Python subprocess isolate, and what does it not?

<details><summary>Answer</summary>

Isolates crashes (a child's segfault doesn't kill the parent) and lifetime control. Isolates nothing else: same user, filesystem, network, kernel view, and inherited environment.
</details>

**Q3.** Of: subprocess, chmod on the script, user namespaces + overlay, env={}, container with no network + bind-mounted workspace — which actually stop reading ~/.ssh/id_rsa?

<details><summary>Answer</summary>

User namespaces + overlay (the real home isn't mounted), and the container bind-mount design (file doesn't exist in the child's fs). env={} only strips variables; the other two are irrelevant to file reads.
</details>

**Q4.** Why is "block all network" often a failure, and what is the better design?

<details><summary>Answer</summary>

Tasks needing packages/APIs fail → humans bypass or disable the sandbox → worse than before. Better: allowlist egress proxy (package index, approved hosts), logged per flow — function *and* safety.
</details>

**Q5.** Give the isolation ladder levels 0–5 with one mechanism each.

<details><summary>Answer</summary>

0 same process; 1 subprocess; 2 subprocess hygiene (env={}, cwd jail, ulimits); 3 container (namespaces, seccomp, quotas, no network); 4 microVM/gVisor; 5 disposable machine + egress proxy + audit.
</details>

**Q6.** Why do coding agents use git worktrees, and what does that give you that a shared checkout doesn't?

<details><summary>Answer</summary>

One worktree per agent/task: parallel agents can't stomp each other, each task starts clean, and `git diff` per worktree is the audit trail. A shared checkout serializes agents and mixes their diffs.
</details>

**Q7.** MiniHarness's WorkspaceSandbox blocks traversal through its API. Why is that still not a security boundary?

<details><summary>Answer</summary>

It is a policy boundary over tool calls; any code execution tool (subprocess, import) escapes it trivially — the example demonstrates it. Security boundaries must be enforced by the OS/environment, below the agent's reach.
</details>

**Q8.** An agent container needs to run tests that download a package. Design the network policy.

<details><summary>Answer</summary>

Default deny; allowlist the pinned package index over TLS; log the flow; cache packages in a local mirror to make the allowlist stable; task-scoped credentials only. No general egress.
</details>

**Q9.** Why is "run the container as root" almost never the right fix to a permission error in agent setup?

<details><summary>Answer</summary>

It widens blast radius. Escalate the *setup step* minimally (privileged init or host-side provisioner), then run the task unprivileged. Isolation bugs should shrink privileges.
</details>

**Q10.** What makes an execution environment "reproducible" in the sense this course demands for experiments?

<details><summary>Answer</summary>

Pinned dependencies/lockfiles, same image hash, default-off network, allowlisted env vars, recorded hash of the whole setup — plus enough logging that a run's environment can be reconstructed exactly later.
</details>

**Q14.** Name the three axes of the action surface and what each one bounds. Why must they be designed together?

<details><summary>Answer</summary>

Verbs (tool allowlist — which actions exist), nouns (sandbox/workspace — which objects are reachable), quantities (budgets — CPU/memory/time/size caps). Together they bound one blast radius: a verb list without a workspace lets write_file hit /etc; a workspace without budgets admits disk-fill and infinite loops; a budget without a verb list caps nothing you would want.
</details>
