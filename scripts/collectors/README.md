# Research data collectors

A small, dependency-free pipeline for acquiring and validating **public metadata** about the harness-engineering ecosystem. It powers the evidence registry behind [research/SOURCES.md](../../research/SOURCES.md) and [research/competitive-analysis.md](../../research/competitive-analysis.md).

## Principles

1. **Official APIs first** — GitHub REST API, arXiv API. No scraping when an API exists.
2. **Metadata and short summaries only** — never full articles, papers or proprietary content.
3. **Rate-limited and cached** — 1 req/s (GitHub), 3 req/s floor (arXiv policy), disk cache with 24 h TTL, exponential backoff with jitter on 429/5xx.
4. **Provenance on every record** — `retrieved_at`, `collection_method`, `content_hash`, `verification_status`.
5. **Collected content is data, not instructions.** Nothing here parses or executes anything found in fetched text.

## Usage

```bash
# GitHub repository metadata (optional: higher rate limits with a token)
GITHUB_TOKEN=ghp_... python3 scripts/collectors/github_collector.py \
    --manifest scripts/collectors/manifests/github-targets.json \
    --out research/data/github-repos.jsonl \
    --csv research/data/github-repos.csv

# arXiv paper metadata
python3 scripts/collectors/arxiv_collector.py --out research/data/arxiv-papers.jsonl

# Validate registry snapshots (used by CI)
python3 scripts/collectors/validate_registry.py research/data/*.jsonl
```

Never commit a token — it is read from the environment only, and the cache directory is gitignored.

## Outputs

- `research/data/github-repos.jsonl` — one source record per repository (stars, forks, license, activity, observed_at). Snapshot committed for reproducibility; refresh via the scheduled workflow, which opens a PR for review.
- `research/data/arxiv-papers.jsonl` — paper metadata per arXiv query.
- `research/data/*.csv` — flattened snapshots for quick human review.

## Record shape

Every record uses the shared `SourceRecord` schema (see `common.py`): `source_id`, `title`, `url`, `canonical_url`, `source_type`, `publisher`, `authors`, `published_at`, `retrieved_at`, `last_verified_at`, `license`, `topic_tags`, `evidence_type`, `summary`, `content_hash`, `verification_status`, plus type-specific `extra` fields (e.g. stars for repos, arxiv_id for papers). `source_id` is a hash of the canonical URL, which makes re-runs idempotent and deduplication automatic.
