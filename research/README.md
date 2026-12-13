# Research library

Evidence-first research underpinning the Harness Engineering curriculum.

| File | Contents |
| --- | --- |
| [SOURCES.md](SOURCES.md) | The evidence registry — every verified source with retrieval dates and collection method. |
| [literature-review.md](literature-review.md) | What the field says, separated into established practice, emerging findings and open questions. |
| [competitive-analysis.md](competitive-analysis.md) | Evidence-based survey of the learning landscape, with the collected repo matrix. |
| [gap-analysis.md](gap-analysis.md) | Where the ecosystem falls short and how (and how not) this repository responds. |
| [terminology-map.md](terminology-map.md) | Precise boundaries among prompt, context, harness, agent, eval engineering — and the wrong-sense disambiguations. |
| [data/](data/) | Machine-readable snapshots (JSONL/CSV) produced by `scripts/collectors/`. |

## How this research was produced

- All repository metadata: **GitHub REST API**, collected 2026-12-13, one request/second, cached and validated (36 records).
- Paper metadata: **arXiv API** (Atom), collected 2026-12-13 (49 records).
- Articles: fetched and read directly (OpenAI, Anthropic, Martin Fowler) — summaries in SOURCES.md are ours, claims attributed to the originals.
- Star counts are **point-in-time observations** with `retrieved_at` timestamps; they are never quoted as current facts.

## Integrity rules

1. Nothing is cited that was not actually retrieved by this project.
2. Snapshots are committed for reproducibility; refreshes go through the scheduled workflow and a review PR.
3. Summaries and short excerpts only — no redistribution of full third-party content.
4. Anything we could not verify is labeled as an assumption or an open question, never presented as fact.
