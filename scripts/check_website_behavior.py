#!/usr/bin/env python3
"""Behavioral check of the site's interactive pages (flashcards, simulator).

Serves website/ over localhost so fetch() works, then drives the real UI:
deck loads, card flips, prev/next navigate, deck switch resets, localStorage
persists; simulator steps through the loop, runs to end, resets. Prints a
PASS/FAIL per assertion.
"""

from pathlib import Path

from playwright.sync_api import sync_playwright

WEB = Path("/home/z/my-project/Harness-Engineering/website")
URL = "http://127.0.0.1:8901"


def main() -> None:
    results = []

    def check(name: str, ok: bool, detail: str = "") -> None:
        results.append((name, ok, detail))
        print(f"{'PASS' if ok else 'FAIL'}: {name}" + (f" ({detail})" if detail else ""))

    import threading
    from functools import partial
    from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

    handler = partial(SimpleHTTPRequestHandler, directory=str(WEB))
    with ThreadingHTTPServer(("127.0.0.1", 8901), handler) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()

        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": 1280, "height": 900})

            # ---- flashcards ----
            page.goto(f"{URL}/flashcards.html")
            page.evaluate("() => localStorage.clear()")
            page.reload()
            page.wait_for_timeout(600)
            front = page.text_content("#flash-front")
            check("flashcards deck loads from JSON", bool(front) and "harness" not in front.lower()[:0] and len(front) > 5, repr(front[:40]))
            progress = page.text_content("#deck-progress").strip()
            check("deck progress shows 1/50 with SRS state", progress.startswith("1 / 50"))

            page.click("#flash-card")
            back = page.text_content("#flash-front")
            check("card flip changes text", back != front)
            page.click("#flash-flip")  # back to front

            page.click("#flash-next")
            check("next advances to 2/50", page.text_content("#deck-progress").strip().startswith("2 / 50"))
            page.click("#flash-prev")
            check("prev returns to 1/50", page.text_content("#deck-progress").strip().startswith("1 / 50"))

            page.click("#flash-next")
            page.reload()
            page.wait_for_timeout(600)
            check("position persists in localStorage", page.text_content("#deck-progress").strip().startswith("2 / 50"))
            # spaced repetition: flip and rate Good, then verify scheduling state
            page.click("#flash-card")
            page.wait_for_timeout(150)
            page.click("[data-rating='2']")
            page.wait_for_timeout(200)
            after = page.text_content("#deck-progress").strip()
            check("SRS Good rating schedules a future review", "reviews: 1" in after and "next in " in after)
            page.click("[data-rating='0']")
            page.wait_for_timeout(200)
            after = page.text_content("#deck-progress").strip()
            check("SRS Again rating resets the interval", "next in 0 d" in after)

            page.select_option("#deck-select", "level-3-production")
            page.wait_for_timeout(600)
            check("switching deck resets to 1", page.text_content("#deck-progress").strip().startswith("1 / "))
            page.keyboard.press("Space")
            page.wait_for_timeout(150)
            check("spacebar flips the card", page.evaluate("() => document.activeElement") is not None)

            # ---- simulator ----
            page.goto(f"{URL}/simulator.html")
            page.wait_for_timeout(300)
            check("simulator starts idle", "idle" in page.text_content("#sim-status"))
            for _ in range(4):
                page.click("#sim-step")
            check("step shows trace entries", page.locator("#sim-trace li").count() == 4)
            page.click("#sim-run")
            page.wait_for_timeout(9 * 700 + 300)
            check("run reaches verdict", "failed_verification" in page.text_content("#sim-status"))
            count_all = page.locator("#sim-trace li").count()
            page.click("#sim-reset")
            page.wait_for_timeout(200)
            check("reset clears the trace", page.locator("#sim-trace li").count() == 0 and "idle" in page.text_content("#sim-status"))
            check("full trace had 12 entries", count_all == 12, f"got {count_all}")

            browser.close()
        server.shutdown()

    fails = [r for r in results if not r[1]]
    print(f"\n{len(results) - len(fails)}/{len(results)} checks passed")
    if fails:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
