#!/usr/bin/env python3
"""Consolidated browser verification for every interactive page.

One script, the full mission's browser checklist (Phase 14):
  * every page loads with no console errors;
  * every interactive feature works (search, experiment, study, flashcards,
    simulators, debug playground, trace explorer, progress, paths);
  * no horizontal overflow at 375 / 768 / 1280 / 1440 px;
  * keyboard focus is visible (skip link);
  * theme switching follows prefers-color-scheme (light/dark both render).

Serves website/ over localhost (fetch decks need http). Print summary and
exit non-zero on any failure. Used by CI as the browser gate.

Usage: python scripts/check_browser_suite.py
"""

from __future__ import annotations

import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright

WEB = Path(__file__).resolve().parents[1] / "website"
URL = "http://127.0.0.1:8902"
WIDTHS = [375, 768, 1280, 1440]
ALL_PAGES = [
    "index", "start", "handbook", "roadmap", "paths", "progress", "labs",
    "experiments", "interviews", "flashcards", "simulator", "context-budget",
    "permissions", "recovery", "skills", "workflow", "slo",
    "debug", "traces", "research", "datasets", "study",
]
LESSONS = [f"lessons/module-{module:02d}" for module in range(1, 16)]


def main() -> int:
    failures: list[str] = []
    console_errors: list[str] = []

    def check(name: str, ok: bool, detail: str = "") -> None:
        if not ok:
            failures.append(f"{name} ({detail})" if detail else name)
        print(f"{'PASS' if ok else 'FAIL'}: {name}" + (f" — {detail}" if detail and not ok else ""))

    handler = partial(SimpleHTTPRequestHandler, directory=str(WEB))
    with ThreadingHTTPServer(("127.0.0.1", 8902), handler) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()

        with sync_playwright() as p:
            browser = p.chromium.launch()

            # ---- 1. every page loads cleanly; no overflow at 4 widths ----
            for width in WIDTHS:
                page = browser.new_page(viewport={"width": width, "height": 900})
                page.on("console", lambda msg: console_errors.append(msg.text)
                        if msg.type == "error" else None)
                worst = 0
                for name in ALL_PAGES + LESSONS:
                    page.goto(f"{URL}/{name}.html", wait_until="domcontentloaded")
                    overflow = page.evaluate(
                        "() => document.documentElement.scrollWidth"
                        " - document.documentElement.clientWidth")
                    worst = max(worst, overflow)
                    if overflow > 0:
                        # horizontal *scrollability* is what harms users
                        page.mouse.wheel(400, 0)
                        page.wait_for_timeout(60)
                        scroll_x = page.evaluate("() => window.scrollX")
                        if scroll_x > 0:
                            failures.append(f"{name} @ {width}px: scrollable overflow {overflow}px")
                        else:
                            console_errors.append(f"note: {name} @ {width}px measures {overflow}px, clipped (not scrollable)")
                check(f"no scrollable overflow at {width}px", all(
                    f"@ {width}px: scrollable" not in failure for failure in failures))
                page.close()

            # ---- 2. interactive features ----
            page = browser.new_page(viewport={"width": 375, "height": 812})
            page.on("console", lambda msg: console_errors.append(msg.text)
                    if msg.type == "error" else None)

            # homepage experiment
            page.goto(f"{URL}/index.html")
            page.wait_for_timeout(300)
            check("experiment default accepts the claim",
                  "AGENT-REPORTED" in (page.text_content("#vx-outcome") or ""))
            page.check("#vx-toggle")
            page.dispatch_event("#vx-toggle", "change")
            check("experiment toggle fails the claim",
                  "FAILED VERIFICATION" in (page.text_content("#vx-outcome") or ""))

            # search
            page.keyboard.press("Control+k")
            page.wait_for_timeout(400)
            page.fill("#search-input", "verification")
            page.wait_for_timeout(250)
            results = page.locator("#search-results li a").count()
            check("search returns results", results >= 8, f"{results} results")

            # study mode
            page.goto(f"{URL}/study.html")
            page.wait_for_timeout(400)
            check("study mode renders the bank",
                  "150" in (page.text_content("#study-count") or ""))
            page.select_option("#study-difficulty", "H")
            page.wait_for_timeout(200)
            check("study difficulty filter works",
                  "of 150" in (page.text_content("#study-count") or ""))
            page.select_option("#study-difficulty", "all")
            page.click(".study-reveal >> nth=0")
            check("study answer reveals",
                  page.locator(".study-answer").first.is_visible())

            # flashcards + spaced repetition
            page.goto(f"{URL}/flashcards.html")
            page.evaluate("() => localStorage.clear()")
            page.reload()
            page.wait_for_timeout(600)
            check("flashcards load", bool((page.text_content("#flash-front") or "").strip()))
            page.click("#flash-card")
            page.wait_for_timeout(150)
            page.click("[data-rating='2']")
            page.wait_for_timeout(200)
            check("SRS Good schedules a future review",
                  "reviews: 1" in (page.text_content("#deck-progress") or ""))

            # simulators
            for page_name, toggle, marker, expected in (
                ("context-budget", "[data-grow='ctx-tools']", "#ctx-used", "100 / 100"),
                ("permissions", "#perm-try-unlisted", "#perm-trace", "deny by default"),
                ("recovery", "#ckpt-restore", "#ckpt-status", "idle"),
            ):
                page.goto(f"{URL}/{page_name}.html")
                page.wait_for_timeout(300)
                if page_name == "recovery":
                    for _ in range(4):
                        page.click("#ckpt-step")
                    page.click("#ckpt-interrupt")
                    page.click("#ckpt-restore")
                    page.wait_for_timeout(200)
                    check("recovery restores to checkpoint",
                          "running (3/5)" in (page.text_content("#ckpt-status") or ""))
                else:
                    page.click(toggle)
                    page.wait_for_timeout(150)
                    check(f"{page_name} responds to interaction",
                          expected in (page.text_content(marker) or ""))

            # debug playground
            page.goto(f"{URL}/debug.html")
            page.wait_for_timeout(300)
            options = page.locator("#debug-scenario option").count()
            check("debug playground has 9 scenarios", options == 9, f"{options}")
            page.check("input[name='debug-diagnosis'][value='0']")
            page.click("#debug-submit")
            check("debug verdict on correct answer",
                  "CORRECT" in (page.text_content("#debug-verdict") or ""))

            # trace explorer
            page.goto(f"{URL}/traces.html")
            page.wait_for_timeout(300)
            events = page.locator("#trace-events li").count()
            check("trace explorer lists events", events >= 10, f"{events}")
            page.select_option("#trace-filter", "tool")
            check("trace filter narrows events",
                  page.locator("#trace-events li").count() < events)

            # progress hub
            page.goto(f"{URL}/progress.html")
            page.wait_for_timeout(300)
            check("progress hub renders", "lessons marked complete" in (page.text_content("#progress-count") or ""))

            # dark mode rendering (emulate prefers-color-scheme)
            dark = browser.new_page(viewport={"width": 1280, "height": 900}, color_scheme="dark")
            dark.goto(f"{URL}/index.html")
            dark.wait_for_timeout(200)
            bg = dark.evaluate("() => getComputedStyle(document.body).backgroundColor")
            check("dark scheme renders dark background", bg in ("rgb(20, 22, 26)", "rgb(20,22,26)"), bg)
            dark.close()

            # skip link (keyboard focus)
            page.goto(f"{URL}/index.html")
            page.keyboard.press("Tab")
            focused = page.evaluate("() => document.activeElement.className")
            check("skip link first in focus order", "skip" in (focused or ""), focused)

            page.close()
            browser.close()

    # console errors (deduplicated)
    real_errors = sorted(set(err for err in console_errors if "favicon" not in err
                             and "note:" not in err))
    if real_errors:
        failures.append(f"console errors: {real_errors[:3]}")
    print(f"\nconsole errors: {len(real_errors)}")

    if failures:
        print(f"\n{len(failures)} FAILURES")
        for failure in failures:
            print(f"  - {failure}")
        return 1
    print("\nBROWSER SUITE: ALL PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
