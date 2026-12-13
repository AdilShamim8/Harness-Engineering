"""arXiv paper metadata collector for the evidence pipeline.

Queries the official arXiv API (Atom feed) for agent-harness-related
research and writes registry JSONL records. Stores metadata and short
summaries only — never full papers.

Usage:
    python scripts/collectors/arxiv_collector.py --out research/data/arxiv-papers.jsonl

The arXiv API terms of use ask for no more than 1 request per 3 seconds;
the collector's rate limiter is set accordingly.
"""

from __future__ import annotations

import argparse
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import urlencode

sys.path.insert(0, str(Path(__file__).parent))
from common import RateLimitedFetcher, SourceRecord, make_source_id, utcnow, write_jsonl  # noqa: E402

ATOM_NS = "{http://www.w3.org/2005/Atom}"

DEFAULT_QUERIES = [
    "all:LLM agent framework",
    "all:software engineering agents benchmark",
    "all:agent tool use",
    "all:LLM judge reliability",
    "all:prompt injection agent",
]

# arXiv asks for a delay of 3 seconds between requests.
FETCHER = RateLimitedFetcher(min_interval=3.0)


def arxiv_url(query: str, max_results: int = 10) -> str:
    return "https://export.arxiv.org/api/query?" + urlencode(
        {"search_query": query, "start": 0, "max_results": max_results, "sortBy": "relevance"}
    )


def parse_feed(body: str) -> list[dict]:
    root = ET.fromstring(body)
    entries = []
    for entry in root.findall(f"{ATOM_NS}entry"):
        arxiv_id = (entry.findtext(f"{ATOM_NS}id") or "").rsplit("/", 1)[-1]
        authors = [author.findtext(f"{ATOM_NS}name") for author in entry.findall(f"{ATOM_NS}author")]
        published = (entry.findtext(f"{ATOM_NS}published") or "")[:10]
        title = " ".join((entry.findtext(f"{ATOM_NS}title") or "").split())
        summary = " ".join((entry.findtext(f"{ATOM_NS}summary") or "").split())[:400]
        entries.append({"arxiv_id": arxiv_id, "authors": authors, "published": published, "title": title, "summary": summary})
    return entries


def to_record(paper: dict, query: str, retrieved_at: str) -> SourceRecord:
    canonical = f"https://arxiv.org/abs/{paper['arxiv_id']}"
    return SourceRecord(
        source_id=make_source_id(canonical),
        title=paper["title"],
        url=canonical,
        canonical_url=canonical,
        source_type="arxiv_paper",
        publisher="arXiv (Cornell University)",
        authors=paper["authors"],
        published_at=paper["published"],
        retrieved_at=retrieved_at,
        last_verified_at=retrieved_at,
        license="arXiv metadata license (see arXiv terms of use)",
        topic_tags=["research", "agent-harness", query],
        evidence_type="primary_source",
        summary=paper["summary"],
        verification_status="verified",
        extra={"arxiv_id": paper["arxiv_id"], "collection_method": "arXiv API (Atom feed)"},
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--max-results", type=int, default=10)
    args = parser.parse_args()

    retrieved_at = utcnow()
    records: list[SourceRecord] = []
    failures: list[str] = []
    for query in DEFAULT_QUERIES:
        try:
            body = FETCHER.fetch(arxiv_url(query, args.max_results))
            papers = parse_feed(body)
        except Exception as err:  # noqa: BLE001
            failures.append(f"{query}: {err}")
            continue
        for paper in papers:
            records.append(to_record(paper, query, retrieved_at))
        print(f"ok   [{len(papers):2d} papers] {query}")

    count = write_jsonl(records, args.out)
    print(f"\nwritten: {count} records -> {args.out}")
    if failures:
        print(f"failures ({len(failures)}):")
        for failure in failures:
            print(f"  - {failure}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
