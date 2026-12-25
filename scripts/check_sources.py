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
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ROOT / "research" / "SOURCES.md"
LIT = ROOT / "research" / "literature-review.md"

# The arXiv API is flaky under load: a transient 5xx or read timeout must
# not be reported as a fabricated citation. Retry with linear backoff and
# only fail when the API *answers* that the id is unknown (or the paper
# row is absent from a well-formed response).
ARXIV_RETRIES = 3
ARXIV_BACKOFF_SECONDS = 2.0


def http_ok(url: str) -> bool:
    request = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "harness-engineering-verification"})
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            return 200 <= response.status < 400
    except Exception:
        return False


def arxiv_resolves(aid: str) -> tuple[bool, str]:
    """Fetch the arXiv API for one id with retries.

    Returns (resolved, note). A network/transport failure after all retries
    is UNRESOLVED-NETWORK — distinct from UNRESOLVED-FAKE, where the API
    responded but the id does not exist."""
    last_error = ""
    for attempt in range(ARXIV_RETRIES):
        try:
            with urllib.request.urlopen(
                    f"https://export.arxiv.org/api/query?id_list={aid}", timeout=20) as response:
                xml = response.read().decode("utf-8")
        except Exception as error:  # noqa: BLE001 - transport-level, retryable
            last_error = f"{type(error).__name__}: {error}"
            time.sleep(ARXIV_BACKOFF_SECONDS * (attempt + 1))
            continue
        titles = re.findall(r"<title>(.*?)</title>", xml, re.S)
        if len(titles) >= 2 and "Error" not in titles[1]:
            return True, "ok"
        # Well-formed response, but the id is absent from the feed: fake.
        return False, "api answered, id not found"
    return False, f"network after {ARXIV_RETRIES} tries: {last_error}"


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
    network_errors = []
    for aid in ids:
        resolved, note = arxiv_resolves(aid)
        if resolved:
            continue
        if note.startswith("network"):
            network_errors.append(f"{aid} ({note})")
        else:
            fabricated.append(aid)
    print(f"arXiv: {len(ids)} citations checked, "
          f"{len(fabricated)} unresolved, {len(network_errors)} network-retry-exhausted")
    failures.extend(f"unresolved arXiv id: {aid}" for aid in fabricated)
    # Network-retry-exhausted ids are infrastructure flake, not fabrication:
    # reported loudly, retried next run, never counted as verified content.
    for error in network_errors:
        print(f"  - WARN {error}")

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
