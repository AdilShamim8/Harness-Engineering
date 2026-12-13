"""GitHub repository metadata collector.

Fetches public repository metadata from the official GitHub REST API for
every repository listed in ``manifests/github-targets.json`` and writes an
evidence-registry JSONL snapshot plus a review CSV.

Usage:
    python scripts/collectors/github_collector.py \
        --manifest scripts/collectors/manifests/github-targets.json \
        --out research/data/github-repos.jsonl

Set GITHUB_TOKEN in the environment to raise the API rate limit (the token
is only read from the environment, never stored or committed).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from common import (  # noqa: E402
    RateLimitedFetcher,
    SourceRecord,
    content_hash,
    make_source_id,
    utcnow,
    write_csv,
    write_jsonl,
)

API_ROOT = "https://api.github.com/repos"

# Repositories that 301-redirect (moved/renamed) are followed; the record
# stores the canonical URL the API actually resolved to.


def fetch_repo(fetcher: RateLimitedFetcher, full_name: str, token: str | None) -> dict:
    url = f"{API_ROOT}/{full_name}"
    headers = {"Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = f"token {token}"
    body = fetcher.fetch(url, headers)
    return json.loads(body)


def to_record(data: dict, observed_at: str, topic_tags: list[str]) -> SourceRecord:
    license_id = (data.get("license") or {}).get("spdx_id") or "None"
    canonical = data.get("html_url", "")
    summary = (data.get("description") or "").strip()
    return SourceRecord(
        source_id=make_source_id(canonical),
        title=(data.get("full_name") or canonical),
        url=f"https://github.com/{data.get('full_name', '')}",
        canonical_url=canonical,
        source_type="github_repo",
        publisher=f"{data.get('owner', {}).get('login', '')} (GitHub)",
        authors=[data.get("owner", {}).get("login", "")],
        published_at=data.get("created_at", ""),
        retrieved_at=observed_at,
        last_verified_at=observed_at,
        license=license_id,
        topic_tags=topic_tags,
        evidence_type="official_doc",
        summary=summary[:300],
        content_hash=content_hash(json.dumps(data, sort_keys=True)),
        verification_status="verified",
        extra={
            "owner": data.get("owner", {}).get("login", ""),
            "repository_name": data.get("name", ""),
            "stars": data.get("stargazers_count"),
            "forks": data.get("forks_count"),
            "open_issues": data.get("open_issues_count"),
            "archived": data.get("archived"),
            "default_branch": data.get("default_branch", ""),
            "last_push_at": data.get("pushed_at", ""),
            "created_at_api": data.get("created_at", ""),
            "language": data.get("language"),
            "collection_method": "GitHub REST API v3 (repos endpoint)",
        },
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path, help="JSONL output path")
    parser.add_argument("--csv", type=Path, default=None, help="optional CSV snapshot path")
    args = parser.parse_args()

    manifest = json.loads(args.manifest.read_text())
    targets = manifest["targets"] if isinstance(manifest, dict) else manifest
    token = os.environ.get("GITHUB_TOKEN") or None
    fetcher = RateLimitedFetcher(min_interval=1.0)
    observed_at = utcnow()

    records: list[SourceRecord] = []
    failures: list[str] = []
    for target in targets:
        full_name = target["repo"]
        tags = target.get("tags", [])
        try:
            data = fetch_repo(fetcher, full_name, token)
        except Exception as err:  # noqa: BLE001 - record the failure, keep going
            failures.append(f"{full_name}: {err}")
            continue
        if "full_name" not in data:
            failures.append(f"{full_name}: API error - {data.get('message', 'unknown')}")
            continue
        records.append(to_record(data, observed_at, tags))
        print(f"ok   {data['full_name']:<50} stars={data.get('stargazers_count')}")

    count = write_jsonl(records, args.out)
    if args.csv:
        write_csv(
            records,
            args.csv,
            columns=["source_id", "title", "source_type", "license", "retrieved_at", "verification_status", "summary"],
        )

    print(f"\nwritten: {count} records -> {args.out}")
    if failures:
        print(f"failures ({len(failures)}):")
        for failure in failures:
            print(f"  - {failure}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
