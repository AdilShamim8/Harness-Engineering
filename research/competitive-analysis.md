# Competitive analysis — the harness-engineering learning landscape

**Method:** repository metadata collected 2026-12-13 via the GitHub REST API (see [data/github-repos.jsonl](data/github-repos.jsonl), 36 records); content inspected by direct fetch of READMEs and course pages for the major entries. Star counts are point-in-time observations, not current values. Raw numbers are deliberately rounded in prose; the JSONL keeps exact figures.

## Directly relevant repositories

| Repository | Stars | Forks | License | Last push | What it is |
| --- | --- | --- | --- | --- | --- |
| walkinglabs/learn-harness-engineering | 27,143 | 3,141 | MIT | 2026-11-24 | Project-based course: 14 lectures, 8 projects, one capstone product (Electron knowledge-base app); harness templates in 16 languages; frontier design breakdowns (Pi, Claude Code, Codex, DeepSeek). |
| lopopolo/harness-engineering | 2,783 | 279 | CC-BY-4.0 | 2026-07-18 | Anthology/field guide by the author of the OpenAI essay; agent context bundle. Reading material, not a runnable course. |
| Gloriaameng/Awesome-Agent-Harness | 465 | 65 | CC-BY-4.0 | 2026-12-10 | Survey list: 168 references, 34 evidence-coded systems, 30 evaluation entries. Research-oriented. |
| yenanjing/awesome-harness-engineering | 20 | 7 | none | 2026-12-12 | Chinese-language link list. |
| to-real/awesome-agent-harness | 8 | 13 | CC0-1.0 | 2026-08-16 | Link list. |
| harness-engineer/awesome-harness-engineering | 4 | 2 | none | 2026-04-29 | Link list. |

**Reading of the field:** one dominant course (walkinglabs, project-based, product-centric), one curated reading list with real research coding (Gloriaameng), and several thin lists. The walkinglabs course's structure — lectures plus one evolving capstone product — is proven and good; its center of gravity is a single app build.

## Educational benchmarks (what great learning repos look like)

Collected the same day: donnemartin/system-design-primer (~290k class), kamranahmedse/developer-roadmap, jwasham/coding-interview-university, codecrafters-io/build-your-own-x, microsoft/generative-ai-for-beginners, microsoft/ai-agents-for-beginners, mlabonne/llm-course, karpathy/LLM101n, sindresorhus/awesome. Patterns that recur across all of them:

1. **One clear promise** on the landing page, answerable in 30 seconds.
2. **Progressive structure** with explicit prerequisites and effort estimates.
3. **Runnable material** — code you can execute, not screenshots of code.
4. **Community legibility** — contribution paths, issue templates, roadmaps.
5. **Honest scope statements** — what the project is *not*.

## Evidence-based competitive matrix

| Question | walkinglabs | lopopolo | Gloriaameng | This repo |
| --- | --- | --- | --- | --- |
| Progressive beginner→production curriculum? | Partial (course arc) | ✗ | ✗ | ✅ 15 modules, 4 levels, 5 role paths |
| Runnable reference harness (no framework)? | ✗ (projects build an app) | ✗ | ✗ | ✅ MiniHarness, 20 components, offline + deterministic |
| Works with no API key? | Partial | n/a | n/a | ✅ fully offline core |
| Failure-injection pedagogy (Break step)? | Partial | ✗ | ✗ | ✅ every lab has an explicit break step |
| Controlled experiments with published method? | ✗ | ✗ | ✗ | ✅ Same Model, Different Harness + ablations |
| Benchmark catalog with licenses/schemas? | ✗ | ✗ | Partial (eval entries) | ✅ 12 cards |
| Architecture case studies of real systems? | Partial (design breakdowns) | ✗ | Partial (coded systems) | ✅ 10 studies + comparison |
| Interview preparation with provenance? | ✗ | ✗ | ✗ | ✅ bank + challenges + mocks, labeled |
| Active-recall material (flashcards/quizzes)? | ✗ | ✗ | ✗ | ✅ 200 cards + per-module quizzes |
| Multilingual? | ✅ templates | ✗ | ✗ | ✗ English-first (honest gap) |

## What exists, what's missing

**Exists and works:** project-based courses around a single app; curated surveys; excellent primary essays. **Missing from the landscape (our contribution):**

1. A **framework-free reference runtime** you build component by component — the walkinglabs course builds a product, not a reusable harness library.
2. **Evaluation-first pedagogy**: a controlled experiment suite where learners *measure* harness effects rather than trust claims.
3. **Interview/career material** for harness-adjacent roles with honest provenance — nobody in this niche provides it.
4. **Cross-cutting labs** (injection defense, concurrency, replay debugging) that map 1:1 to the failure modes documented in the primary essays.

**Positioning:** complement, not competitor — we cross-link the primary essays and walkinglabs as the project-based companion, while providing the runtime, experiments and career material the niche lacks.

## Threats to validity

- Star counts measure attention, not quality; low-star lists were inspected for content before dismissal.
- The matrix assesses public-facing material at collection time; internal course content may differ.
- We assessed competitors against *our* goals — a different goal function (e.g., "fastest onboarding video") would rank differently.
