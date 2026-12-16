#!/usr/bin/env python3
"""Live verification of the research evidence base.

Checks (read-only, no side effects):
  1. every source URL in research/SOURCES.md mandatory table responds 200;
  2. every arXiv ID cited in research/literature-review.md resolves to a
     real paper via the arXiv API (fabricated references are a hard failure);
  3. the JSONL snapshots in research/data/ pass the schema validator.

Prints one PASS/FAIL per group; exits non-zero on any failure.
Usage: python scripts/check_sources.py
"""

from __future__ import annotations

import re
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ROOT / "research" / "SOURCES.md"
LIT = ROOT / "research" / "literature-review.md"


def http_ok(url: str) -> bool:
    request = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "harness-engineering-verification"})
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            return 200 <= response.status < 400
    except Exception:
        return False


def main() -> int:
    failures: list[str] = []

    # 1. mandatory source URLs
    text = SOURCES.read_text(encoding="utf-8")
    section = text.split("## Mandatory foundational sources", 1)[1].split("\n## ", 1)[0]
    urls = re.findall(r"\((https?://[^)]+)\)", section)
    dead = [url for url in urls if not http_ok(url)]
    print(f"sources: {len(urls)} mandatory URLs checked, {len(dead)} dead")
    failures.extend(f"dead source: {url}" for url in dead)

    # 2. arXiv citations resolve to real papers
    lit = LIT.read_text(encoding="utf-8")
    ids = sorted(set(re.findall(r"arxiv\.org/abs/(\d{4}\.\d{4,5})", lit)))
    fabricated = []
    for aid in ids:
        try:
            with urllib.request.urlopen(
                    f"https://export.arxiv.org/api/query?id_list={aid}", timeout=15) as response:
                xml = response.read().decode("utf-8")
        except Exception:
            fabricated.append(aid)
            continue
        titles = re.findall(r"<title>(.*?)</title>", xml, re.S)
        if len(titles) < 2 or "Error" in titles[1]:
            fabricated.append(aid)
    print(f"arXiv: {len(ids)} citations checked, {len(fabricated)} unresolved")
    failures.extend(f"unresolved arXiv id: {aid}" for aid in fabricated)

    # 3. JSONL snapshots pass the schema validator
    snapshots = sorted((ROOT / "research" / "data").glob("*.jsonl"))
    result = subprocess.run(
        ["python3", str(ROOT / "scripts" / "collectors" / "validate_registry.py"),
         *[str(path) for path in snapshots]],
        capture_output=True, text=True, check=False)
    validator_ok = result.returncode == 0
    validator_state = "OK" if validator_ok else "FAILED"
    print(f"validator: {len(snapshots)} JSONL snapshots, {validator_state}")
    if not validator_ok:
        failures.append(f"validator failed: {result.stdout[-200:]}")

    if failures:
        print(f"\n{len(failures)} FAILURES")
        for failure in failures:
            print(f"  - {failure}")
        return 1
    print("\nSOURCES: ALL VERIFIED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
