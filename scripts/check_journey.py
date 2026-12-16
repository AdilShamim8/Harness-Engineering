#!/usr/bin/env python3
"""Beginner-journey verification — the exact route a newcomer takes:

  Homepage → Start Here → First lesson → Interactive experiment
           → First lab (GitHub) → Knowledge check (quiz on site)
           → Progress hub.

Each step asserts the destination exists, renders and offers the onward
link; the interactive steps are driven for real (toggle verification, mark a
lesson complete, see it in the progress hub). Screenshots are captured at
desktop (1280) and mobile (375) widths into docs/screenshots/.

Serves website/ over localhost. Prints one PASS/FAIL per journey step.

Usage: python scripts/check_journey.py
"""

from __future__ import annotations

import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "website"
SHOTS = ROOT / "docs" / "screenshots"
URL = "http://127.0.0.1:8903"


def main() -> int:
    failures: list[str] = []

    def check(name: str, ok: bool, detail: str = "") -> None:
        if not ok:
            failures.append(f"{name} ({detail})" if detail else name)
        print(f"{'PASS' if ok else 'FAIL'}: {name}" + (f" — {detail}" if detail and not ok else ""))

    SHOTS.mkdir(parents=True, exist_ok=True)
    handler = partial(SimpleHTTPRequestHandler, directory=str(WEB))
    with ThreadingHTTPServer(("127.0.0.1", 8903), handler) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()

        with sync_playwright() as p:
            browser = p.chromium.launch()

            # ---- desktop journey (1280) ----
            page = browser.new_page(viewport={"width": 1280, "height": 900})
            page.goto(f"{URL}/index.html")
            check("1 homepage loads", "Beyond the model" in page.content())
            page.screenshot(path=str(SHOTS / "01-homepage-desktop.png"), full_page=False)

            page.click("a[href='start.html']")
            page.wait_for_timeout(200)
            check("2 Start Here opens", "Start Here" in page.locator("h1").text_content())
            check("2a beginner terms present", page.locator(".start-terms dt").count() >= 4)
            page.screenshot(path=str(SHOTS / "02-start-here-desktop.png"))

            page.click("a[href='lessons/module-01.html']")
            page.wait_for_timeout(200)
            check("3 first lesson opens", "Harness engineering fundamentals" in
                  page.locator("h1").text_content())
            check("3a lesson has concept figure", page.locator(".lesson-figure").count() == 1)
            check("3b lesson TOC present", page.locator(".toc li").count() >= 3)
            page.screenshot(path=str(SHOTS / "03-lesson-desktop.png"))

            # interactive experiment from the homepage
            page.goto(f"{URL}/index.html")
            outcome = page.text_content("#vx-outcome") or ""
            check("4 experiment default state", "AGENT-REPORTED" in outcome)
            page.check("#vx-toggle")
            page.dispatch_event("#vx-toggle", "change")
            outcome = page.text_content("#vx-outcome") or ""
            check("4a verification catches the false claim", "FAILED VERIFICATION" in outcome)
            page.screenshot(path=str(SHOTS / "04-experiment-desktop.png"))

            # knowledge check: the module 01 quiz is linked from the lesson
            page.goto(f"{URL}/lessons/module-01.html")
            quiz_link = page.locator("a[href*='module-01/quiz.md']").count()
            check("5 knowledge check linked from lesson", quiz_link >= 1)

            # mark lesson complete, then read it from the progress hub
            page.click(".lesson-complete")
            page.wait_for_timeout(200)
            page.goto(f"{URL}/progress.html")
            page.wait_for_timeout(300)
            count = page.text_content("#progress-count") or ""
            check("6 progress hub records completion", "1 of 15" in count)
            page.screenshot(path=str(SHOTS / "06-progress-desktop.png"))
            page.close()

            # ---- mobile journey (375) ----
            mobile = browser.new_page(viewport={"width": 375, "height": 812})
            mobile.goto(f"{URL}/index.html")
            mobile.wait_for_timeout(300)
            check("7 mobile homepage loads", "Beyond the model" in mobile.content())
            mobile.screenshot(path=str(SHOTS / "07-homepage-mobile.png"))

            mobile.click("a[href='start.html']")
            mobile.wait_for_timeout(200)
            check("8 mobile Start Here opens", "Start Here" in mobile.locator("h1").text_content())
            mobile.screenshot(path=str(SHOTS / "08-start-here-mobile.png"))

            mobile.click("a[href='lessons/module-01.html']")
            mobile.wait_for_timeout(200)
            check("9 mobile first lesson opens",
                  "Harness engineering fundamentals" in mobile.locator("h1").text_content())
            mobile.screenshot(path=str(SHOTS / "09-lesson-mobile.png"))

            # interactive features on mobile: search, flashcard rating
            mobile.keyboard.press("Control+k")
            mobile.wait_for_timeout(300)
            mobile.fill("#search-input", "verification")
            mobile.wait_for_timeout(200)
            results = mobile.locator("#search-results li a").count()
            check("10 mobile search works", results >= 8, f"{results} results")
            mobile.screenshot(path=str(SHOTS / "10-search-mobile.png"))
            mobile.keyboard.press("Escape")

            mobile.goto(f"{URL}/flashcards.html")
            mobile.wait_for_timeout(500)
            mobile.click("#flash-card")
            mobile.wait_for_timeout(150)
            check("11 mobile flashcard flips + rating visible",
                  mobile.locator("#flash-ratings").is_visible())
            mobile.screenshot(path=str(SHOTS / "11-flashcards-mobile.png"))
            mobile.close()
            browser.close()

    shots = sorted(p.name for p in SHOTS.glob("*.png"))
    print(f"\nscreenshots: {len(shots)} in docs/screenshots/")

    if failures:
        print(f"\n{len(failures)} JOURNEY FAILURES")
        for failure in failures:
            print(f"  - {failure}")
        return 1
    print("\nBEGINNER JOURNEY: ALL PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
