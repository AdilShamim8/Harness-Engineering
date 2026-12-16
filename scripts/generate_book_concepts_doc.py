#!/usr/bin/env python3
"""Generate docs/BOOK-CONCEPTS.md (human-readable) from
research/book-concepts.json (machine-readable). One direction only —
the JSON is the source of truth, this renders it.

Usage: python scripts/generate_book_concepts_doc.py
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "research" / "book-concepts.json"
OUT = ROOT / "docs" / "BOOK-CONCEPTS.md"

ORDER = ["MISSING", "NEEDS_IMPROVEMENT", "VERIFIED", "IMPLEMENTED_UNTESTED", "SOURCE_UNAVAILABLE"]


def main() -> None:
    data = json.loads(SRC.read_text(encoding="utf-8"))
    concepts = data["concepts"]
    rows = ["| ID | Concept | Source (verified) | Significance | Existing coverage | Integration | Lab | Status |", "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for concept in concepts:
        rows.append("| " + " | ".join([
            concept["concept_id"], concept["concept_name"],
            concept["source"], concept["significance"][:140],
            concept["existing_coverage"].split(" — ")[0],
            concept["integration"], concept["lab_opportunity"],
            concept["status"],
        ]) + " |")

    counts = {status: 0 for status in ORDER}
    for concept in concepts:
        counts[concept["status"]] = counts.get(concept["status"], 0) + 1
    summary = " · ".join(f"{status}: {count}" for status, count in counts.items() if count)

    doc = f"""# Book concepts — source-to-concept registry (human-readable)

Generated from `research/book-concepts.json` (regenerate with
`python scripts/generate_book_concepts_doc.py`). Book availability and the
no-scraping policy are recorded in `research/books-registry.json`: all five
books are real and identified, but their licensed text is paywalled and was
not accessed from this environment — only public TOCs, catalog metadata and
the authors' public companion repositories were used. No book content is
quoted or republished anywhere in this repository.

**Assessment commit:** `{data['registry_commit']}` · **Concepts:** {len(concepts)} ({summary})

## Priority order (80/20)

1. {chr(10).join(f"- **{item}**" for item in data['summary']['high_priority_integration'])}
2. Medium: {', '.join(data['summary']['medium_priority'])}
3. Deliberately not integrated: {data['summary']['deliberately_not_integrated'][0]}

## Full registry

{chr(10).join(rows)}

## Method and honesty rules

- A concept enters this registry only with a *verified* source reference: a
  public TOC entry, a catalog record, or a public companion repository
  inspected on the recorded date. Where only a title is visible, that is all
  that is claimed — no chapter content is inferred or fabricated.
- Coverage was measured by scanning `chapters/module-01..15`, `labs/` and
  `harness/` on 2026-12-16 (baseline `ecd5a4e`), not assumed.
- Concepts the books share with the existing curriculum (loops, memory,
  tools, planning, evaluation, multi-agent) are marked
  ALREADY_COVERED/VERIFIED — the mission's value concentrates in the six
  high-priority gaps, and the curriculum is *not* expanded for size.
- Every integrated concept is cross-checked against the repo's verified
  primary sources (OpenAI/Anthropic/Fowler essays, 13 verified arXiv
  citations in `research/literature-review.md`) — book TOCs alone never
  justify a technical claim.
"""
    OUT.write_text(doc, encoding="utf-8")
    print(f"wrote {OUT} ({len(concepts)} concepts)")


if __name__ == "__main__":
    main()
