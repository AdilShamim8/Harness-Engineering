# Harness Engineering

> A model can reason. A harness makes its work reliable.

**Harness Engineering** is a free, open-source learning ecosystem for building reliable AI agents. Learn the engineering behind agent runtimes, tool execution, persistent state, security, evaluation and observability — then build, break, measure and improve your own harness.

[![Website](https://img.shields.io/badge/website-adilshamim8.github.io%2FHarness--Engineering-blue)](https://adilshamim8.github.io/Harness-Engineering/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![CI](https://github.com/AdilShamim8/Harness-Engineering/actions/workflows/ci.yml/badge.svg)](https://github.com/AdilShamim8/Harness-Engineering/actions/workflows/ci.yml)

**Tagline:** Build reliable AI agents — from first principles to production.

---

## Why this exists

Frontier models can reason, plan and write code — yet agents built on them still fail on real work. They exhaust their context mid-task, mark untested features as done, repeat the same mistake across sessions, and cannot recover when interrupted. The gap between a demo and a dependable system is not a better model. It is the engineering wrapped around the model.

That engineering discipline is called **harness engineering**. As Birgitta Böckeler puts it: **Agent = Model + Harness** — the harness is everything in an AI agent except the model itself. OpenAI describes the same shift as *"humans steer, agents execute"*: when agents write the code, engineers design the environments, feedback loops and guardrails that make the work reliable. Anthropic's research on long-running agents shows that structured state, verifiable feature lists and disciplined session routines turn a struggling single-shot agent into one that ships.

This repository teaches that discipline end to end — with runnable code, not just notes.

## What is a harness?

A minimal agent is a loop: send context to a model, get a tool call, execute it, feed the result back. A *harness* is everything else that makes the loop reliable:

```mermaid
flowchart LR
    subgraph Model
        M[LLM<br/>reasoning core]
    end
    subgraph Harness[The harness — everything except the model]
        direction TB
        C[Context manager<br/>budgets · retrieval · compaction]
        P[Planner & executor<br/>decomposition · retries · timeouts]
        T[Tool layer<br/>typed schemas · validation · permissions]
        S[State & memory<br/>checkpoints · event log · recovery]
        V[Verification<br/>tests · policy gates · acceptance checks]
        O[Observability<br/>traces · token accounting · replay]
    end
    U[Task / spec] --> C
    C <--> M
    M <--> T
    T --> S
    S --> V
    V -->|verified result| R[Deliverable]
    O -.records everything.-> C
    O -.-> P
    O -.-> T
```

The curriculum walks through every box in this diagram, first as theory, then as code you write yourself.

## The learning methodology

This project extends the methodology used across this ecosystem of repositories:

**Read → Do → Break → Perform → Review**

1. **Read** — first-principles explanations grounded in verified sources.
2. **Do** — build the smallest runnable version of the concept yourself.
3. **Break** — deliberately inject the failure the concept defends against, and watch things fail.
4. **Perform** — run it under load, interruption, and adversarial input in the labs.
5. **Review** — check results against measurable completion criteria, then test yourself with active recall.

## What you will build

| Artifact | Description |
| --- | --- |
| **[MiniHarness](harness/)** | A reference Python agent runtime — pluggable model providers, typed tools, permissions, state, checkpoints, sandboxing, verification, tracing and replay. Fully offline and deterministic: **no API key required**. |
| **[16 hands-on labs](labs/)** | From a minimal agent loop to prompt-injection defense, concurrent tools and regression evaluation. Each with failure injection, tests and a rubric. |
| **[3 capstones](capstones/)** | A reliable coding agent, an enterprise workflow agent, and a long-running autonomous research agent. |
| **[Harness Benchmark Lab](experiments/)** | *Same Model, Different Harness* — a controlled, reproducible experiment comparing five harness configurations on identical tasks, with real measured results. |
| **[Interview bank](interviews/)** | 150+ questions, 25 runnable coding challenges, system-design cases, mock interviews and 200 flashcards — every item provenance-labeled. |

## Curriculum roadmap

Four levels, fifteen modules, from absolute beginner to production engineering:

| Level | Modules | You will be able to... |
| --- | --- | --- |
| **1 · Foundations** | [01 Fundamentals](chapters/module-01) · [02 Agent loops & lifecycle](chapters/module-02) · [03 Specifications & context](chapters/module-03) | Explain models vs. agents vs. harnesses; build an agent loop; manage context budgets and compaction. |
| **2 · Core engineering** | [04 Tools, MCP & skills](chapters/module-04) · [05 State & memory](chapters/module-05) · [06 Execution environments](chapters/module-06) · [07 Planning & orchestration](chapters/module-07) | Build typed tool layers, persistent state, sandboxes and orchestrators that recover from failure. |
| **3 · Production engineering** | [08 Security & governance](chapters/module-08) · [09 Evaluation & verification](chapters/module-09) · [10 Observability & debugging](chapters/module-10) · [11 Distributed & multi-agent](chapters/module-11) | Defend against prompt injection, design benchmarks, debug from traces, coordinate multiple agents. |
| **4 · Advanced engineering** | [12 Performance & economics](chapters/module-12) · [13 Long-running agents](chapters/module-13) · [14 Research & harness optimization](chapters/module-14) · [15 Capstones & career](chapters/module-15) | Optimize cost per successful task, run agents for days, run ablation studies, and defend your design in interviews. |

Full details: [ROADMAP.md](ROADMAP.md). Learning paths for specific backgrounds: [paths/](paths/).

## Research, not opinion

Every foundational claim in this repository links to a verified source record in [research/SOURCES.md](research/SOURCES.md). The curriculum is built on primary material — the [OpenAI](https://openai.com/index/harness-engineering/) and [Anthropic](https://www.anthropic.com/research/effective-harnesses-for-long-running-agents) harness engineering essays, [Birgitta Böckeler's Martin Fowler article](https://martinfowler.com/articles/harness-engineering.html), and the public documentation of real agent systems (Codex, Claude Code, OpenHands, SWE-agent and more — see [case-studies/](case-studies/)).

- [research/competitive-analysis.md](research/competitive-analysis.md) — evidence-based survey of the ecosystem, with collected repo metadata.
- [datasets/](datasets/) — catalog of benchmark datasets (SWE-bench, Terminal-Bench, Harbor, τ²-Bench) with licenses, schemas and acquisition instructions.
- [experiments/](experiments/) — reproducible experiments with raw results, sample sizes and limitations. Results are generated by actual execution; anything not run is labeled **NOT RUN** with the reason.

## Quick start (offline, no API key)

```bash
git clone https://github.com/AdilShamim8/Harness-Engineering.git
cd Harness-Engineering

# The ten-step quickstart: define an agent, register tools, configure
# permissions, execute, capture events, checkpoint, fail on purpose,
# recover, evaluate, report — one file, ~2 minutes, fully deterministic
python examples/quickstart.py

# Run the deterministic mock-model agent end to end
python -m harness.cli demo

# Run the full offline test suite
pip install -e ".[dev]"
pytest
```

MiniHarness ships with a deterministic mock model, so every example in the curriculum runs without any API key, paid service or GPU. Optional adapters for hosted model APIs are clearly separated.

The quickstart's ten steps map to the course: steps 1–3 are Modules 01–04
and 08 (agent, tools, permissions); step 4 is Module 02 (the loop); step 5
is Module 10 (events as ground truth); steps 6–8 are Modules 05 and 13
(checkpoint, interruption, resume — the write happens exactly once); step 9
is Module 09 (criteria against artifacts); step 10 is the run report you
should be able to produce for any agent you build. `tests/test_examples.py`
runs the whole path in CI.

## The website

**<https://adilshamim8.github.io/Harness-Engineering/>** — the whole course, readable on the site:

- **[Handbook](https://adilshamim8.github.io/Harness-Engineering/handbook.html)** — all 15 lessons rendered with table of contents, navigation and mark-as-complete (kept in your browser).
- **[Start Here](https://adilshamim8.github.io/Harness-Engineering/start.html)** — zero-prerequisites onboarding with a 30-second first exercise.
- **[Home experiment](https://adilshamim8.github.io/Harness-Engineering/)** — toggle independent verification on the homepage and watch an agent's false completion claim get caught.
- **[Simulators](https://adilshamim8.github.io/Harness-Engineering/simulator.html)** — step the agent loop, the context budget, tool permissions and checkpoint recovery.
- **[Debug playground](https://adilshamim8.github.io/Harness-Engineering/debug.html)** — nine failure scenarios to diagnose with progressive hints.
- **[Study mode](https://adilshamim8.github.io/Harness-Engineering/study.html)** — the interview bank with filters and hidden answers; **[flashcards](https://adilshamim8.github.io/Harness-Engineering/flashcards.html)** with spaced repetition (SM-2-lite).
- **[Research](https://adilshamim8.github.io/Harness-Engineering/research.html)** and **[datasets](https://adilshamim8.github.io/Harness-Engineering/datasets.html)** — the evidence registry and benchmark cards.
- Local search on every page (Ctrl/Cmd+K), light and dark themes, no tracking.

The site is generated from canonical sources by `scripts/build_website.py` and regenerated on every deploy — it cannot drift from the repository.

## Learning paths

Short on time or coming from a specific background? [paths/](paths/) contains focused routes — beginner, backend engineer, AI/ML engineer, forward-deployed engineer and research-oriented — plus 30/60/90-day schedules with estimated effort.

## Interview preparation

The [interviews/](interviews/) directory contains an original question bank across 15 categories, runnable coding challenges with test cases and reference solutions, 15 system-design cases, take-home assignments and complete mock interviews. Every question carries one of three provenance labels: `VERIFIED PUBLIC INTERVIEW EXPERIENCE`, `DERIVED FROM PUBLIC JOB REQUIREMENTS` or `ORIGINAL PRACTICE QUESTION` — original questions are never attributed to a company as real interview material.

## Contributing

Issues and pull requests are welcome — see [CONTRIBUTING.md](CONTRIBUTING.md) for the workflow and the repository's quality standards in [docs/QUALITY-STANDARDS.md](docs/QUALITY-STANDARDS.md). External-source attribution for everything in this repository is recorded in [docs/ATTRIBUTION.md](docs/ATTRIBUTION.md).

## Related repositories

This repository is part of a connected learning ecosystem — same methodology, different lenses:

- [System-Design-For-AI](https://github.com/AdilShamim8/System-Design-For-AI) — designing AI systems end to end
- [AI-Engineering](https://github.com/AdilShamim8/AI-Engineering) — the AI engineering landscape
- [Agentic-AI-Roadmap-with-Notes-and-Projects](https://github.com/AdilShamim8/Agentic-AI-Roadmap-with-Notes-and-Projects) — agentic AI, guided
- [Context-Engineering](https://github.com/AdilShamim8/Context-Engineering) — context windows and retrieval
- [Prompt-Engineering](https://github.com/AdilShamim8/Prompt-Engineering) — the prompt layer
- [Agentic-AI-Eval-Harness](https://github.com/AdilShamim8/Agentic-AI-Eval-Harness) — evaluation infrastructure
- [FDE-Field-Guide](https://github.com/AdilShamim8/FDE-Field-Guide) — forward-deployed engineering
- [GenAI-Roadmap-with-Notes-and-Projects](https://github.com/AdilShamim8/GenAI-Roadmap-with-Notes-and-Projects) — generative AI foundations

## License & citation

Code and original content are released under the [MIT License](LICENSE). If this repository helped your work or teaching, cite it:

```bibtex
@software{shamim_harness_engineering,
  author  = {Adil Shamim},
  title   = {Harness Engineering: An Open-Source Handbook, Roadmap and Research Laboratory},
  url     = {https://github.com/AdilShamim8/Harness-Engineering},
  year    = {2026}
}
```

**Target website:** <https://adilshamim8.github.io/Harness-Engineering/>
