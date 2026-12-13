# Literature review — what the field actually says

Status: **living document** · Evidence base: the sources in [SOURCES.md](SOURCES.md) (retrieved 2026-12-13). This review distinguishes *established engineering practice* (documented by multiple independent production teams) from *emerging findings* (single-team essays and early research) and *open research questions*.

## 1. The definition is converging

Three independent, high-signal sources published compatible definitions within a year:

- **OpenAI** (harness engineering essay): when agents execute, human engineering shifts to "designing environments, specifying intent, and building feedback loops and guardrails"; "humans steer, agents execute."
- **Anthropic** (effective harnesses for long-running agents): reliability comes from structured state, verifiable feature lists, disciplined session routines — not from bigger models.
- **Böckeler** (Martin Fowler site): the harness is "everything in an AI agent except the model itself" — Agent = Model + Harness — split into *guides* (feedforward) and *sensors* (feedback).

**Established:** the harness is the engineering surface; the model is a component you consume. **Emerging:** how far "outer harness" work extends beyond coding (Böckeler names behaviour harnessing as unsolved).

## 2. Long-running agents fail in known, repeatable ways

Anthropic documents three failure modes that recur across teams: **one-shotting** (attempting too much, exhausting context mid-implementation), **premature victory** (declaring done on superficial evidence), and **untested completions** (unit-test-only verification). The countermeasures they report are all harness-side: a dedicated **initializer agent**, a durable **JSON feature inventory** (200+ entries, `passes: false` default, tests not removable by the agent), **incremental progress with clean state**, and a **session startup routine** (read logs, pick highest-priority unfinished feature, run a sanity check before new work).

**Emerging:** whether a single general-purpose agent beats specialized multi-agent splits is explicitly an open question in their post. **Open:** generalization beyond full-stack web apps.

## 3. Verification is the load-bearing wall

The OpenAI essay's core move is redefining failures as missing capabilities: ask "what capability is missing, and how do we make it legible and enforceable," not "try harder." Their mechanisms: AGENTS.md as a **table of contents** (~100 lines, not an encyclopedia), knowledge in a structured docs tree with progressive disclosure, **enforce invariants, not implementations** (layered architecture, custom linters whose errors inject remediation steps into agent context), and ephemeral local observability so agents can validate startup-time targets themselves.

Böckeler systematizes this into **computational vs. inferential sensors**: deterministic checks (types, tests, linters) are fast, cheap and reliable; inferential checks (LLM judges) add semantic coverage but are slow and non-deterministic — keep quality **left** by ordering sensors by cost and criticality.

**Research agrees on the judge caveat:** multiple 2025–2026 studies stress-test LLM judges and find ranking instability when the judge changes ([2502.06193](https://arxiv.org/abs/2502.06193), [2610.30512](https://arxiv.org/abs/2610.30512), [2611.04090](https://arxiv.org/abs/2611.04090)), and classical test-theory metrics can mislead ([2609.29709](https://arxiv.org/abs/2609.29709)). One study explicitly proposes "harnessing" judges for reliability ([2603.05399](https://arxiv.org/abs/2603.05399)). Verification-first oversight also mitigates silent tool-failure fabrication ([2611.28341](https://arxiv.org/abs/2611.28341)).

## 4. Security is an arms race with real structure

Prompt injection is the defining attack class for agents. The defense literature splits into: **structured separation** of instructions from data (StruQ, [2402.06363](https://arxiv.org/abs/2402.06363)), **preference-optimization training** (SecAlign, [2410.05451](https://arxiv.org/abs/2410.05451)), and **runtime detection/benchmarking** of indirect injection through task tampering ([2611.07640](https://arxiv.org/abs/2611.07640)) and web content (WebInject, [2505.11717](https://arxiv.org/abs/2505.11717)). An empirical study of real agent deployments finds tools are routinely **over-privileged** relative to what tasks need ([2606.20023](https://arxiv.org/abs/2606.20023)) — least privilege is measurable, not just a slogan.

**Established (engineering consensus):** untrusted content must never override the instruction hierarchy; deny-by-default tool permissions. **Open:** complete injection resistance remains unproven; treat any single defense as partial.

## 5. Benchmarks are becoming harness-aware

The evaluation ecosystem moved from static QA to executable environments: SWE-bench (real issues, test-verified), Terminal-Bench (terminal tasks via Harbor), τ²-Bench (dual-control tool-use with simulated users). Tool-use capability itself scales with model size ([2401.07324](https://arxiv.org/abs/2401.07324)), which makes *same model, different harness* comparisons the natural next question — exactly the experiment framework this repository builds in [experiments/](../experiments/). Production benchmarking is its own discipline ([2609.21267](https://arxiv.org/abs/2609.21267)): separation of dev and held-out sets, contamination control, repeated trials with uncertainty reporting.

## 6. Open questions we track (and teach honestly)

1. **Harness optimization at scale** — automated search over harness configurations exists in research; no consensus method yet.
2. **Behaviour harnessing** (Böckeler's "elephant in the room") — semantic quality control beyond structural checks is unsolved in practice.
3. **Multi-agent vs. single long-running agent** — posed openly by Anthropic; evidence is thin.
4. **Benchmark contamination** — filtering and held-out protocols are known, but leakage detection is manual and imperfect.
5. **Generalization** — the OpenAI team explicitly warns their results "should not be assumed to generalize" beyond their context.

## Implications for this repository

The curriculum order (loop → tools → state → environment → orchestration → security → evaluation → observability → distributed → economics → long-running → research) mirrors how the literature stacks these dependencies. The MiniHarness runtime implements each documented practice as a separate component so every claim in a lesson can be demonstrated — or broken — locally.
