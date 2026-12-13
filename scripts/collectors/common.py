"""Shared infrastructure for all collectors.

Design goals (see docs/QUALITY-STANDARDS.md):
- rate limiting: never exceed 1 request/second by default, with
  exponential backoff on 429/5xx;
- caching: responses cached on disk with a TTL so repeated runs are cheap
  and polite;
- provenance: every record knows when it was retrieved, from where, and by
  which method;
- schema: a single ``SourceRecord`` shape for the evidence registry;
- deduplication: stable ``source_id`` derived from canonical URL.

Collected content is DATA. Nothing in this module parses or obeys
instructions found inside collected text.
"""

from __future__ import annotations

import hashlib
import json
import os
import random
import time
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

CACHE_DIR = Path(os.environ.get("HARNESS_COLLECTOR_CACHE", Path(__file__).parent / ".cache"))
CACHE_TTL_SECONDS = 24 * 60 * 60


def utcnow() -> str:
    """ISO-8601 UTC timestamp with second precision."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def content_hash(payload: str) -> str:
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


@dataclass
class SourceRecord:
    """One row of the evidence registry.

    Common fields (mission spec, Phase 2) plus a free-form ``extra`` dict
    for type-specific fields (repo stars, job seniority, paper authors...).
    """

    source_id: str
    title: str
    url: str
    canonical_url: str
    source_type: str  # github_repo | article | arxiv_paper | benchmark | job_posting
    publisher: str
    authors: list[str] = field(default_factory=list)
    published_at: str = ""
    retrieved_at: str = ""
    last_verified_at: str = ""
    license: str = ""
    topic_tags: list[str] = field(default_factory=list)
    evidence_type: str = ""  # primary_source | official_doc | measured_result | expert_essay | community
    summary: str = ""
    content_hash: str = ""
    verification_status: str = "unverified"  # verified | unverified | stale | gone
    extra: dict[str, Any] = field(default_factory=dict)

    def to_jsonl(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False, sort_keys=True)


def make_source_id(canonical_url: str) -> str:
    """Stable id: hash of the canonical URL (dedup key)."""
    return hashlib.sha1(canonical_url.encode("utf-8")).hexdigest()[:12]


class RateLimitedFetcher:
    """HTTP fetcher with a token-bucket rate limit, cache and backoff.

    Only metadata endpoints should be fetched through this class. Pages are
    treated strictly as data.
    """

    def __init__(self, min_interval: float = 1.0, max_retries: int = 5, cache_ttl: int = CACHE_TTL_SECONDS):
        self.min_interval = min_interval
        self.max_retries = max_retries
        self.cache_ttl = cache_ttl
        self._last_request = 0.0
        CACHE_DIR.mkdir(parents=True, exist_ok=True)

    def _cache_path(self, url: str) -> Path:
        key = hashlib.sha256(url.encode("utf-8")).hexdigest()
        return CACHE_DIR / f"{key}.json"

    def _cache_get(self, url: str) -> str | None:
        path = self._cache_path(url)
        if not path.exists():
            return None
        entry = json.loads(path.read_text())
        if time.time() - entry["cached_at"] > self.cache_ttl:
            return None
        return entry["body"]

    def _cache_put(self, url: str, body: str) -> None:
        path = self._cache_path(url)
        path.write_text(json.dumps({"cached_at": time.time(), "url": url, "body": body}))

    def fetch(self, url: str, headers: dict[str, str] | None = None) -> str:
        cached = self._cache_get(url)
        if cached is not None:
            return cached

        last_error: Exception | None = None
        for attempt in range(1, self.max_retries + 1):
            wait = self.min_interval - (time.time() - self._last_request)
            if wait > 0:
                time.sleep(wait)
            self._last_request = time.time()

            request = urllib.request.Request(url, headers={"User-Agent": "harness-engineering-collector/1.0", **(headers or {})})
            try:
                with urllib.request.urlopen(request, timeout=30) as response:
                    body = response.read().decode("utf-8", errors="replace")
                self._cache_put(url, body)
                return body
            except urllib.error.HTTPError as err:
                last_error = err
                if err.code in (403, 429) or err.code >= 500:  # rate limit or server issue: back off
                    time.sleep(min(60.0, (2 ** attempt) + random.random()))
                    continue
                raise  # 404 etc. are permanent: do not retry
            except (urllib.error.URLError, TimeoutError) as err:
                last_error = err
                time.sleep(min(60.0, (2 ** attempt) + random.random()))
        raise RuntimeError(f"fetch failed after {self.max_retries} attempts: {url} ({last_error})")


def write_jsonl(records: list[SourceRecord], path: Path) -> int:
    """Write records, deduplicating on source_id. Returns rows written."""
    path.parent.mkdir(parents=True, exist_ok=True)
    seen: set[str] = set()
    rows: list[str] = []
    for record in records:
        if record.source_id in seen:
            continue
        seen.add(record.source_id)
        rows.append(record.to_jsonl())
    path.write_text("\n".join(rows) + ("\n" if rows else ""))
    return len(rows)


def write_csv(records: list[SourceRecord], path: Path, columns: list[str]) -> int:
    """Flatten selected fields to CSV for quick human review."""
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [",".join(columns)]
    for record in records:
        d = asdict(record)
        cells = []
        for column in columns:
            value = d.get(column, "")
            if isinstance(value, (list, dict)):
                value = json.dumps(value, ensure_ascii=False)
            cells.append(str(value).replace(",", ";").replace('"', "'"))
        lines.append(",".join(cells))
    path.write_text("\n".join(lines) + "\n")
    return len(records)
