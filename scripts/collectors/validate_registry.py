"""Validate evidence-registry JSONL snapshots.

Checks every record against the source-record schema: required fields
present and correctly typed, no duplicate source_ids, verification_status
in the allowed set. Exits non-zero with an actionable message on any
violation so CI can gate on it.

Usage:
    python scripts/collectors/validate_registry.py research/data/github-repos.jsonl [more.jsonl ...]
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

REQUIRED_FIELDS = [
    "source_id",
    "title",
    "url",
    "canonical_url",
    "source_type",
    "publisher",
    "authors",
    "published_at",
    "retrieved_at",
    "last_verified_at",
    "license",
    "topic_tags",
    "evidence_type",
    "summary",
    "content_hash",
    "verification_status",
]
ALLOWED_SOURCE_TYPES = {"github_repo", "article", "arxiv_paper", "benchmark", "job_posting"}
ALLOWED_VERIFICATION = {"verified", "unverified", "stale", "gone"}
LIST_FIELDS = {"authors", "topic_tags"}


def validate_file(path: Path) -> tuple[int, list[str]]:
    errors: list[str] = []
    seen: set[str] = set()
    count = 0
    for line_number, line in enumerate(path.read_text().splitlines(), start=1):
        if not line.strip():
            continue
        count += 1
        try:
            record = json.loads(line)
        except json.JSONDecodeError as err:
            errors.append(f"{path}:{line_number}: invalid JSON ({err.msg})")
            continue
        for field in REQUIRED_FIELDS:
            if field not in record:
                errors.append(f"{path}:{line_number}: missing required field '{field}' — add it to the record")
        if record.get("source_type") not in ALLOWED_SOURCE_TYPES:
            errors.append(f"{path}:{line_number}: source_type '{record.get('source_type')}' not in {sorted(ALLOWED_SOURCE_TYPES)}")
        if record.get("verification_status") not in ALLOWED_VERIFICATION:
            errors.append(
                f"{path}:{line_number}: verification_status '{record.get('verification_status')}' not in "
                f"{sorted(ALLOWED_VERIFICATION)}"
            )
        for field in LIST_FIELDS:
            if not isinstance(record.get(field), list):
                errors.append(f"{path}:{line_number}: field '{field}' must be a JSON array")
        source_id = record.get("source_id", "")
        if source_id in seen:
            errors.append(f"{path}:{line_number}: duplicate source_id '{source_id}' — deduplicate before validating")
        seen.add(source_id)
        if not record.get("url", "").startswith("https://") and not record.get("url", "").startswith("http://"):
            errors.append(f"{path}:{line_number}: url must be an absolute http(s) URL")
    return count, errors


def main() -> int:
    if len(sys.argv) < 2:
        print("usage: validate_registry.py <registry.jsonl> [...]")
        return 2
    total_errors = 0
    for argument in sys.argv[1:]:
        path = Path(argument)
        if not path.exists():
            print(f"ERROR {path}: file does not exist")
            total_errors += 1
            continue
        count, errors = validate_file(path)
        status = "OK" if not errors else "FAIL"
        print(f"{status} {path} ({count} records)")
        for error in errors:
            print(f"  - {error}")
        total_errors += len(errors)
    if total_errors:
        print(f"\n{total_errors} problem(s) found. Fix the listed records and re-run.")
        return 1
    print("All records valid.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
