#!/usr/bin/env python3
"""Derive the content registry from canonical files — no hand-typed counts.

Writes data/registry.json with counts and inventories derived from the
actual content directories (chapters, labs, capstones, interviews,
flashcards, datasets, paths, research). The website generator and the
consistency test read this file, so a page can never claim a count that
drifted from reality (audit finding: "counts on the pages are typed into
the generator rather than derived from files").

Usage: python scripts/derive_registry.py [--check]
  --check: re-derive and compare with the committed registry.json;
           exit 1 on drift (used in CI).
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def count_questions() -> int:
    text = (ROOT / "interviews" / "question-bank.md").read_text(encoding="utf-8")
    return len(re.findall(r"^\d+\.\s", text, re.M))


def count_categories() -> int:
    text = (ROOT / "interviews" / "question-bank.md").read_text(encoding="utf-8")
    return len(re.findall(r"^## Category", text, re.M))


def count_table_rows(path: Path) -> int:
    text = path.read_text(encoding="utf-8")
    return len(re.findall(r"^\| \d+ ", text, re.M))


def count_bold_numbered(path: Path, prefix: str) -> int:
    text = path.read_text(encoding="utf-8")
    return len(re.findall(rf"^\*\*{prefix}", text, re.M))


def count_flashcards() -> int:
    total = 0
    for deck in sorted((ROOT / "flashcards").glob("*.json")):
        data = json.loads(deck.read_text(encoding="utf-8"))
        total += len(data["cards"])
    return total


def count_modules() -> int:
    return len([p for p in (ROOT / "chapters").glob("module-*") if p.is_dir()])


def count_labs() -> int:
    return len([p for p in (ROOT / "labs").glob("lab-*") if p.is_dir()])


def count_capstones() -> int:
    return len([p for p in (ROOT / "capstones").glob("*") if p.is_dir()])


def count_dataset_cards() -> int:
    return len(list((ROOT / "datasets").glob("*.md"))) - 1  # README.md is not a card


def count_research_sources() -> int:
    text = (ROOT / "research" / "SOURCES.md").read_text(encoding="utf-8")
    entries = re.findall(r"^\| \d+ ", text, re.M)
    return len(entries)


def count_paths() -> int:
    """Role paths are exactly what curriculum.json declares (the files it
    lists under 'paths'); schedules are counted separately."""
    data = json.loads((ROOT / "data" / "curriculum.json").read_text(encoding="utf-8"))
    return len(data.get("paths", []))


def registry() -> dict:
    chapters = ROOT / "chapters"
    modules = sorted(chapters.glob("module-*"))
    lessons = [m for m in modules if (m / "lesson.md").exists()]
    quizzes = [m for m in modules if (m / "quiz.md").exists()]
    examples = [m for m in modules if (m / "examples").exists()]
    interview_prep = [m for m in modules if (m / "interview-prep.md").exists()]
    return {
        "version": 1,
        "derived_from": "canonical files in the repository",
        "counts": {
            "modules": len(modules),
            "lessons": len(lessons),
            "quizzes": len(quizzes),
            "module_examples": len(examples),
            "interview_prep_files": len(interview_prep),
            "labs": count_labs(),
            "capstones": count_capstones(),
            "interview_questions": count_questions(),
            "interview_categories": count_categories(),
            "coding_challenges": count_table_rows(ROOT / "interviews" / "coding-challenges.md"),
            "system_design_cases": count_bold_numbered(
                ROOT / "interviews" / "system-design-cases.md", r"\d+\."),
            "take_home_assignments": count_table_rows(ROOT / "interviews" / "take-homes.md"),
            "mock_interviews": count_bold_numbered(
                ROOT / "interviews" / "mock-interviews.md", r"Session \d+"),
            "flashcards": count_flashcards(),
            "flashcard_decks": len(list((ROOT / "flashcards").glob("*.json"))),
            "dataset_cards": count_dataset_cards(),
            "research_sources": count_research_sources(),
            "role_paths": count_paths(),
            "schedules": len(json.loads((ROOT / "data" / "curriculum.json")
                                        .read_text(encoding="utf-8")).get("schedules", [])),
        },
    }


def main() -> int:
    check = "--check" in sys.argv
    reg = registry()
    target = ROOT / "data" / "registry.json"
    if check:
        if not target.exists():
            print("registry: MISSING — run scripts/derive_registry.py and commit it")
            return 1
        committed = json.loads(target.read_text(encoding="utf-8"))
        if committed != reg:
            print("registry: DRIFT — committed registry.json does not match the files")
            for key in reg["counts"]:
                old, new = committed["counts"].get(key), reg["counts"][key]
                if old != new:
                    print(f"  {key}: committed={old} derived={new}")
            return 1
        print(f"registry: OK ({len(reg['counts'])} counts match the files)")
        return 0
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(reg, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"registry: written with {len(reg['counts'])} derived counts")
    for key, value in reg["counts"].items():
        print(f"  {key}: {value}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
