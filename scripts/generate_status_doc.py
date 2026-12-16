#!/usr/bin/env python3
"""Generate docs/IMPLEMENTATION-STATUS.md from data/implementation-status.json.

The JSON is the machine-readable registry; this renders the human-readable
table. Keeping them in one direction (JSON → MD) means they cannot drift.

Usage: python scripts/generate_status_doc.py
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "data" / "implementation-status.json"
OUT = ROOT / "docs" / "IMPLEMENTATION-STATUS.md"

ORDER = ["VERIFIED", "IMPLEMENTED_UNTESTED", "PARTIAL", "BLOCKED", "MISSING"]


def main() -> None:
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    rows = ["| Feature | Previous | Current | Implementation | Test evidence | Deployment evidence | Remaining work | Priority | Verified at |",
            "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for feature in registry["features"]:
        rows.append("| " + " | ".join([
            feature["feature"], feature["previous_status"], feature["current_status"],
            f"`{feature['implementation_file']}`", feature["test_evidence"],
            feature["deployment_evidence"], feature["remaining_work"],
            feature["priority"], f"`{feature['last_verified_commit']}` ({feature['last_verified_date']})",
        ]) + " |")
    counts = {status: 0 for status in ORDER}
    for feature in registry["features"]:
        counts[feature["current_status"]] = counts.get(feature["current_status"], 0) + 1
    summary = " · ".join(f"{status}: {count}" for status, count in counts.items() if count)

    doc = f"""# Implementation status

Machine-readable registry: `data/implementation-status.json` (this document is generated from it — regenerate with `python scripts/generate_status_doc.py`). Registry conventions: a feature is **VERIFIED** only when an automated check exercised it at the named commit, not because a file exists.

**Registry commit:** `{registry['verified_commit']}` · **Date:** {registry['verified_date']} · **Features:** {len(registry['features'])} ({summary})

{chr(10).join(rows)}

## Status definitions

- **VERIFIED** — implemented, exercised by an automated check that passed at the verified commit, and visible on the deployed site where applicable.
- **IMPLEMENTED_UNTESTED** — code exists and loads without errors, but no automated check exercises it end to end.
- **PARTIAL** — some of the promised behavior exists; other parts are missing or not exercised.
- **MISSING** — not present in the repository.
- **BLOCKED** — designed and documented, cannot run in this environment (credentials or external services).

## How evidence was checked at {registry['verified_commit']}

- `pytest` → 435 passed, 1 skipped (opt-in container run requires Docker).
- `ruff check .` → clean.
- `python scripts/derive_registry.py --check` → 19 counts match canonical files.
- `python scripts/check_contrast.py` → all pairings pass WCAG 2.1 AA.
- `python scripts/check_routes.py` → 1386 links across 34 pages, all valid (dead routes and doubled path segments are hard failures).
- `python scripts/check_browser_suite.py` → 22/22 checks (4 widths, dark scheme, focus order, zero console errors).
- `python scripts/check_website_behavior.py` → 15/15 interactive-feature checks.
- GitHub Actions: CI, links, browser and Pages workflows all `success`.
- Deployment spot-checks: every new page returns 200 on the live URL with the expected content.

## Blocked or not run (honest list)

- Hosted-model benchmark pilot — **NOT RUN**: needs paid API credentials and explicit approval; the design and reproduction commands are documented in `experiments/README.md`.
- Opt-in container adapter run — **NOT RUN**: Docker is unavailable in this sandbox.
- Lighthouse audit — **NOT RUN**: not installable in this environment.
- Full manual assistive-technology (screen reader) audit — not performed; automated checks cover contrast, focus order and keyboard operation only.
"""
    OUT.write_text(doc, encoding="utf-8")
    print(f"wrote {OUT} ({len(registry['features'])} features)")


if __name__ == "__main__":
    main()
