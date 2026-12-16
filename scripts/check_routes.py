#!/usr/bin/env python3
"""Route validation for the generated website.

Checks every internal link on every generated page:
  * relative hrefs/srcs resolve to real files under website/ (or anchors
    that exist in the page's own markup);
  * no link contains doubled path segments (the chapters/chapters/ class of bug);
  * external links are syntactically valid absolute https URLs.

Run after scripts/build_website.py. Exits non-zero on any broken route.

Usage: python scripts/check_routes.py
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from urllib.parse import urlparse

WEB = Path(__file__).resolve().parents[1] / "website"
HREF_RE = re.compile(r'(?:href|src)="([^"]+)"')
EXTERNAL = re.compile(r"^https?://", re.I)


def main() -> int:
    broken: list[str] = []
    pages = sorted(WEB.rglob("*.html"))
    checked = 0
    for page in pages:
        rel = page.relative_to(WEB).as_posix()
        html = page.read_text(encoding="utf-8")
        anchors = set(re.findall(r'id="([^"]+)"', html))
        # <a name=...> legacy anchors count too
        anchors.update(re.findall(r'<a name="([^"]+)"', html))
        for target in HREF_RE.findall(html):
            checked += 1
            if target.startswith(("mailto:", "data:", "javascript:")):
                continue
            if EXTERNAL.match(target):
                parsed = urlparse(target)
                if not parsed.netloc:
                    broken.append(f"{rel}: external link without host: {target}")
                continue
            if target.startswith("#"):
                if target[1:] not in anchors:
                    broken.append(f"{rel}: missing anchor #{target[1:]}")
                continue
            # doubled segment check (chapters/chapters/, labs/labs/, ...)
            segments = [seg for seg in re.split(r"[#/]", target.split("?")[0]) if seg]
            for a_seg, b_seg in zip(segments, segments[1:], strict=False):
                if a_seg == b_seg:
                    broken.append(f"{rel}: doubled path segment in {target}")
            resolved = (page.parent / target.split("#")[0].split("?")[0])
            if not resolved.exists():
                broken.append(f"{rel}: dead route {target}")
                continue
            if "#" in target and target.split("#")[0] == "":
                continue
    print(f"routes: checked {checked} links across {len(pages)} pages")
    if broken:
        print(f"BROKEN ({len(broken)}):")
        for item in broken[:40]:
            print(f"  - {item}")
        return 1
    print("routes: ALL VALID")
    return 0


if __name__ == "__main__":
    sys.exit(main())
