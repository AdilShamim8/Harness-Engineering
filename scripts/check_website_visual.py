#!/usr/bin/env python3
"""Screenshot every website page at desktop and mobile widths for visual check.

Saves JPEGs to /tmp/render/site/. Also reports per-page horizontal overflow
(any element wider than the viewport) so cut-off text is caught mechanically.
"""

from pathlib import Path

from playwright.sync_api import sync_playwright

WEB = Path("/home/z/my-project/Harness-Engineering/website")
OUT = Path("/tmp/render/site")
PAGES = ["index", "roadmap", "labs", "experiments", "interviews", "flashcards", "simulator"]
SIZES = [("desktop", 1280, 900), ("mobile", 375, 812)]

def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for size_name, width, height in SIZES:
            page = browser.new_page(viewport={"width": width, "height": height})
            for name in PAGES:
                page.goto(f"file://{WEB}/{name}.html")
                page.wait_for_timeout(300)
                # flashcards: click through one card so the deck loads
                if name == "flashcards":
                    page.wait_for_timeout(400)
                # simulator: step a few turns so the trace is visible
                if name == "simulator":
                    for _ in range(6):
                        page.click("#sim-step")
                    page.wait_for_timeout(200)
                overflow = page.evaluate(
                    "() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
                page.screenshot(path=str(OUT / f"{name}-{size_name}.jpg"),
                                full_page=True, quality=60, type="jpeg")
                print(f"{name}-{size_name}: overflow={overflow}px")
            page.close()
        browser.close()

if __name__ == "__main__":
    main()
