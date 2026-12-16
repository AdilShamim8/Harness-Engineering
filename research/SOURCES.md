# Sources — the evidence registry

Every foundational claim in this repository links back to a record here. Machine-readable snapshots live in `data/` (JSONL/CSV, produced by `scripts/collectors/`); this file is the human-readable view.

**Registry conventions:** `retrieved` = when we last fetched/verified the source; `type` = evidence class. Papers are verified via the arXiv API; repositories via the GitHub REST API; articles by direct fetch. Nothing below is listed without having been actually retrieved by this project.

## Mandatory foundational sources

<!-- re-verified 2026-12-16: all 8 URLs respond 200; live star counts on
     2026-12-16 — walkinglabs 27,222; openai/codex 138,738; harbor 8,107
     (each up from the 2026-12-13 snapshot recorded below, as expected for
     growing repositories; per-date observations are the registry's unit). -->


| # | Source | Retrieved | Type | Notes |
| --- | --- | --- | --- | --- |
| 1 | [Harness engineering: leveraging Codex in an agent-first world](https://openai.com/index/harness-engineering/) — OpenAI (Ryan Lopopolo) | 2026-12-13 | primary source (engineering essay) | 5-month agent-first product build; "humans steer, agents execute"; AGENTS.md as map not manual; invariant enforcement; agent-to-agent review loops; tech-debt garbage collection. Self-noted caveat: results depend on this repo's specific investment and "should not be assumed to generalize". |
| 2 | [Effective harnesses for long-running agents](https://www.anthropic.com/research/effective-harnesses-for-long-running-agents) — Anthropic | 2026-12-13 | primary source (research essay) | Failure modes: one-shotting, premature victory, untested completions. Solutions: initializer agent, JSON feature list (200+ items, `passes:false` default), incremental progress, session startup routine, human-style testing via browser automation. Code in Anthropic's autonomous-coding quickstart. |
| 3 | [Harness engineering for coding agent users](https://martinfowler.com/articles/harness-engineering.html) — Birgitta Böckeler (Thoughtworks), Martin Fowler site | 2026-12-13 | expert essay (secondary synthesis) | Agent = Model + Harness. Guides vs. sensors (feedforward vs. feedback). Computational vs. inferential controls. Maintainability / architecture-fitness / behaviour harness. Harnessability, ambient affordances, Ashby's Law. |
| 4 | [walkinglabs/learn-harness-engineering](https://github.com/walkinglabs/learn-harness-engineering) | 2026-12-13 | course (direct competitor) | 14 lectures, 8 projects, one capstone product; templates in 16 languages; MIT. 27,143 stars / 3,141 forks (observed 2026-12-13). |
| 5 | [Gloriaameng/Awesome-Agent-Harness](https://github.com/Gloriaameng/Awesome-Agent-Harness) | 2026-12-13 | survey list (direct competitor) | "168 references, 34 evidence-coded systems, 30 evaluation entries" (per repo description). CC-BY-4.0. 465 stars (observed 2026-12-13). |
| 6 | [openai/codex](https://github.com/openai/codex) | 2026-12-13 | official code (open-source agent) | Open-source coding agent CLI. Apache-2.0. 138,142 stars (observed 2026-12-13). |
| 7 | [anthropics/claude-quickstarts](https://github.com/anthropics/claude-quickstarts) | 2026-12-13 | official examples | Quickstart projects incl. the autonomous-coding companion referenced by source 2. MIT. 22,477 stars (observed 2026-12-13). |
| 8 | [harbor-framework/harbor](https://github.com/harbor-framework/harbor) | 2026-12-13 | benchmark framework | Harness evaluation framework for terminal agents. Apache-2.0. 7,988 stars (observed 2026-12-13). |

## Additional verified sources (selected)

### Harness-engineering community

| Source | Retrieved | Notes |
| --- | --- | --- |
| [lopopolo/harness-engineering](https://github.com/lopopolo/harness-engineering) | 2026-12-13 | Ryan Lopopolo's anthology and field guide. CC-BY-4.0. 2,783 stars. |
| [harness-engineer/awesome-harness-engineering](https://github.com/harness-engineer/awesome-harness-engineering) | 2026-12-13 | Small list, no license file. 4 stars. |
| [yenanjing/awesome-harness-engineering](https://github.com/yenanjing/awesome-harness-engineering) | 2026-12-13 | Chinese-language list. No license file. 20 stars. |
| [to-real/awesome-agent-harness](https://github.com/to-real/awesome-agent-harness) | 2026-12-13 | CC0-1.0. 8 stars. |

### Agent systems studied in [case-studies/](../case-studies/)

| Source | Retrieved | Notes |
| --- | --- | --- |
| [OpenHands/OpenHands](https://github.com/OpenHands/OpenHands) (formerly All-Hands-AI) | 2026-12-13 | MIT. 95,447 stars. |
| [google-gemini/gemini-cli](https://github.com/google-gemini/gemini-cli) | 2026-12-13 | Apache-2.0. 109,936 stars. |
| [aaif-goose/goose](https://github.com/aaif-goose/goose) (moved from block/goose) | 2026-12-13 | Apache-2.0. 57,582 stars. |
| [Aider-AI/aider](https://github.com/Aider-AI/aider) | 2026-12-13 | Apache-2.0. 50,458 stars. |
| [SWE-agent/SWE-agent](https://github.com/SWE-agent/SWE-agent) (moved from princeton-nlp) | 2026-12-13 | MIT. 20,974 stars. |
| [pydantic/pydantic-ai](https://github.com/pydantic/pydantic-ai) | 2026-12-13 | MIT. 21,671 stars. |
| [langchain-ai/langgraph](https://github.com/langchain-ai/langgraph) | 2026-12-13 | MIT. 46,248 stars. |
| [openai/openai-agents-python](https://github.com/openai/openai-agents-python) | 2026-12-13 | MIT. 31,184 stars. |

### Benchmarks and datasets (full cards in [datasets/](../datasets/))

| Source | Retrieved | Notes |
| --- | --- | --- |
| [SWE-bench/SWE-bench](https://github.com/SWE-bench/SWE-bench) | 2026-12-13 | MIT. 6,329 stars. Real GitHub issues from 12 Python repos. |
| [sierra-research/tau2-bench](https://github.com/sierra-research/tau2-bench) | 2026-12-13 | MIT. 2,611 stars. τ²-Bench: dual-control conversational tool-use. |
| [Terminal-Bench](https://www.tbench.ai/) | 2026-12-13 | Terminal task benchmark site; used via Harbor in our catalog. |

### Peer-reviewed and preprint research (arXiv API, verified 2026-12-13)

Selected relevant records from `data/arxiv-papers.jsonl` (49 collected; the list below is the subset our literature review actually draws on):

| Paper | arXiv ID | Relevance |
| --- | --- | --- |
| StruQ: Defending Against Prompt Injection with Structured Queries | [2402.06363](https://arxiv.org/abs/2402.06363) | Module 08 — structured-query defense separating instructions from data. |
| Automatic and Universal Prompt Injection Attacks against Large Language Models | [2403.04957](https://arxiv.org/abs/2403.04957) | Module 08 — attack surface taxonomy. |
| SecAlign: Defending Against Prompt Injection with Preference Optimization | [2410.05451](https://arxiv.org/abs/2410.05451) | Module 08 — training-time defense complement to runtime defenses. |
| WebInject: Prompt Injection Attack to Web Agents | [2505.11717](https://arxiv.org/abs/2505.11717) | Module 08 — injection through retrieved web content. |
| Beyond Instruction Override: Benchmarking Indirect Prompt Injection with Task-Tampering Attacks | [2611.07640](https://arxiv.org/abs/2611.07640) | Module 08/09 — benchmark design for injection resistance. |
| When Lower Privileges Suffice: Investigating Over-Privileged Tool Selection in LLM Agents | [2606.20023](https://arxiv.org/abs/2606.20023) | Module 08 — empirical least-privilege study. |
| When Tools Fail, Agents Fabricate: Silent Failure and Verification-First Oversight in Tool-Using Agents | [2611.28341](https://arxiv.org/abs/2611.28341) | Module 09/10 — verification-first design. |
| Can LLMs Replace Human Evaluators? An Empirical Study of LLM-as-a-Judge in Software Engineering | [2502.06193](https://arxiv.org/abs/2502.06193) | Module 09 — judge reliability in SE tasks. |
| Judge Reliability Harness: Stress Testing the Reliability of LLM Judges | [2603.05399](https://arxiv.org/abs/2603.05399) | Module 09 — harnessing the judge itself. |
| Three Ways Classical Test Theory Can Mislead About LLM Judges | [2609.29709](https://arxiv.org/abs/2609.29709) | Module 09 — measurement theory for judges. |
| Behind Aggregate Scores: What Systematically Varying Arena-Hard's LLM Judge Reveals | [2610.30512](https://arxiv.org/abs/2610.30512) | Module 09 — judge sensitivity to judge choice. |
| Swapping the Judge Changes the Ranking | [2611.04090](https://arxiv.org/abs/2611.04090) | Module 09 — cross-provider judge replication. |
| Small LLMs Are Weak Tool Learners: A Multi-LLM Agent | [2401.07324](https://arxiv.org/abs/2401.07324) | Module 04 — tool-call capability across model sizes. |
| Efficient Benchmarking in Production: A Study of an Evolving LLM Agent | [2609.21267](https://arxiv.org/abs/2609.21267) | Module 12 — production benchmarking methodology. |

The remaining collected records (kept in the JSONL for completeness) were relevance-filtered out of the review; arXiv full-text search returns adjacent-domain matches. All 49 records carry `verification_status=verified` with the API as collection method.

## How to verify or extend this registry

```bash
# refresh repository metadata (opens a diff in the JSONL snapshots)
GITHUB_TOKEN=... python3 scripts/collectors/github_collector.py \
  --manifest scripts/collectors/manifests/github-targets.json \
  --out research/data/github-repos.jsonl

# add papers
python3 scripts/collectors/arxiv_collector.py --out research/data/arxiv-papers.jsonl

# validate everything (CI runs this too)
python3 scripts/collectors/validate_registry.py research/data/*.jsonl
```

## Non-goals of the registry

- We store **metadata and short summaries**, not full texts. Copyright stays with the authors; links point to the official pages.
- We do **not** redistribute proprietary interview content or scraped articles.
- Star/fork counts are point-in-time observations with `retrieved` timestamps, never presented as current.
