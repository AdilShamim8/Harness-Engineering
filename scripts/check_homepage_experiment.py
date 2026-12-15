#!/usr/bin/env python3
"""Browser test for the homepage verification experiment and Start Here page.

The mission requires the first interactive experiment to be *functional*: the
learner toggles independent verification and observes the outcome change.
This script proves it mechanically with a real browser: default state (no
verification) accepts the agent's claim; toggled state fails it.

Also covers: Start Here page renders; the learning journey is present.

Usage: python scripts/check_homepage_experiment.py  (needs playwright)
"""

from __future__ import annotations

from pathlib import Path

from playwright.sync_api import sync_playwright

WEB = Path(__file__).resolve().parents[1] / "website"


def main() -> int:
    failures: list[str] = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 375, "height": 812})

        page.goto(f"file://{WEB}/index.html")
        outcome = (page.text_content("#vx-outcome") or "").strip()
        if "AGENT-REPORTED" not in outcome:
            failures.append(f"default outcome wrong: {outcome!r}")
        # the run button re-renders with the same outcome
        page.click("#vx-run")
        outcome = (page.text_content("#vx-outcome") or "").strip()
        if "AGENT-REPORTED" not in outcome:
            failures.append(f"after run, outcome wrong: {outcome!r}")

        page.check("#vx-toggle")
        page.dispatch_event("#vx-toggle", "change")
        outcome = (page.text_content("#vx-outcome") or "").strip()
        if "FAILED VERIFICATION" not in outcome:
            failures.append(f"toggled outcome wrong: {outcome!r}")
        events = page.locator("#vx-events li").count()
        if events < 5:
            failures.append(f"too few event lines: {events}")

        # hero and entry points
        for needle in ("Beyond the model.", "Start learning", "learning journey", "Start Here"):
            content = page.content()
            if needle.lower() not in content.lower():
                failures.append(f"homepage missing: {needle}")

        page.goto(f"file://{WEB}/start.html")
        h1 = (page.text_content("h1") or "").strip()
        if h1 != "Start Here":
            failures.append(f"start.html h1 wrong: {h1!r}")
        for needle in ("What is a harness?", "first 30 seconds", "prerequisite check", "pathway"):
            content = page.content()
            if needle.lower() not in content.lower():
                failures.append(f"start page missing: {needle}")

        # nav: every page carries the Start Here link
        page.goto(f"file://{WEB}/roadmap.html")
        if "start.html" not in page.content():
            failures.append("nav missing Start Here link")

        browser.close()

    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        return 1
    print("PASS: verification experiment toggles outcome; Start Here renders; nav updated")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
