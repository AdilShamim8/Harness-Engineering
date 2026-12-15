#!/usr/bin/env python3
"""Validate WCAG contrast ratios for the website palette candidates.

The mission requires: 'Validate contrast before adopting these colors.'
This script computes contrast ratios for every text/surface pairing we
plan to use, in light and dark mode, and reports pass/fail against WCAG
2.1 AA (4.5:1 normal text, 3:1 large text and UI components).

Usage: python scripts/check_contrast.py
"""

from __future__ import annotations


def _linear(channel: float) -> float:
    if channel <= 0.04045:
        return channel / 12.92
    return ((channel + 0.055) / 1.055) ** 2.4


def luminance(hex_color: str) -> float:
    hex_color = hex_color.lstrip("#")
    r, g, b = (int(hex_color[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return 0.2126 * _linear(r) + 0.7152 * _linear(g) + 0.0722 * _linear(b)


def contrast(a: str, b: str) -> float:
    la, lb = luminance(a), luminance(b)
    lighter, darker = max(la, lb), min(la, lb)
    return (lighter + 0.05) / (darker + 0.05)


LIGHT = {
    "page": "#FCFBF8", "surface": "#FFFFFF", "text": "#282C34",
    "secondary": "#646970", "accent": "#344C82", "border": "#DEDBD4",
    # button labels on the accent fill must be near-white for contrast
    "on_accent": "#FCFBF8",
    # decorative borders are subtle by intent; *strong* borders (focus rings,
    # table rules that carry meaning) use the secondary tone, which clears 3:1
    "border_strong": "#646970",
}
DARK = {
    "page": "#14161A", "surface": "#1C1F24", "text": "#F0F0F0",
    "secondary": "#A7ADB7", "accent": "#9DB3E5", "border": "#343840",
    "on_accent": "#14161A",
    "border_strong": "#A7ADB7",
}

PAIRS = [
    # (foreground, background, minimum, label)
    ("text", "page", 4.5, "body text on page"),
    ("text", "surface", 4.5, "body text on surface"),
    ("secondary", "page", 4.5, "secondary text on page"),
    ("secondary", "surface", 4.5, "secondary text on surface"),
    ("accent", "page", 4.5, "accent link on page"),
    ("accent", "surface", 4.5, "accent link on surface"),
    ("on_accent", "accent", 4.5, "button label on accent fill"),
    ("border_strong", "page", 3.0, "strong border (focus/table) against page"),
    ("border_strong", "surface", 3.0, "strong border against surface"),
    ("accent", "page", 3.0, "accent as UI indicator on page"),
]


def main() -> int:
    failures = 0
    for mode, palette in (("light", LIGHT), ("dark", DARK)):
        print(f"{mode} mode:")
        for fg_key, bg_key, minimum, label in PAIRS:
            ratio = contrast(palette[fg_key], palette[bg_key])
            passed = ratio >= minimum
            failures += 0 if passed else 1
            print(f"  {'PASS' if passed else 'FAIL'} {label}: "
                  f"{palette[fg_key]} on {palette[bg_key]} = {ratio:.2f}:1 "
                  f"(needs {minimum}:1)")
    if failures:
        print(f"\n{failures} pairings below their minimum — adjust the palette")
        return 1
    print("\nall pairings pass WCAG 2.1 AA")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
