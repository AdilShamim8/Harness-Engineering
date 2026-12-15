"""Registry consistency: the committed registry.json must match the files.

The registry (scripts/derive_registry.py) derives every count from the
canonical content. This test re-derives it and compares, so a page that
claims a count can never drift from reality — and a registry that was
hand-edited fails loudly.
"""

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_registry_matches_files():
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "derive_registry.py"), "--check"],
        capture_output=True, text=True, check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "registry: OK" in result.stdout


def test_registry_exists_and_has_all_counts():
    registry = json.loads((ROOT / "data" / "registry.json").read_text(encoding="utf-8"))
    counts = registry["counts"]
    expected_keys = {
        "modules", "lessons", "quizzes", "module_examples", "interview_prep_files",
        "labs", "capstones", "interview_questions", "interview_categories",
        "coding_challenges", "system_design_cases", "take_home_assignments",
        "mock_interviews", "flashcards", "flashcard_decks", "dataset_cards",
        "research_sources", "role_paths", "schedules",
    }
    missing = expected_keys - set(counts)
    assert not missing, f"registry is missing counts: {sorted(missing)}"


def test_website_counts_come_from_the_registry():
    """The generator must read registry.json, not type numbers. We check the
    pages do not contradict the registry on the headline counts."""
    registry = json.loads((ROOT / "data" / "registry.json").read_text(encoding="utf-8"))
    counts = registry["counts"]
    home = (ROOT / "website" / "index.html").read_text(encoding="utf-8")
    interviews = (ROOT / "website" / "interviews.html").read_text(encoding="utf-8")
    assert f"{counts['interview_questions']} questions" in home
    assert f"{counts['coding_challenges']} coding challenges" in home
    assert f"{counts['flashcards']} cards" in home
    assert f"{counts['interview_questions']} questions" in interviews
    assert f"{counts['coding_challenges']} runnable problems" in interviews


def test_experiment_table_matches_summary():
    """The experiment page's rows must come from experiments/results/summary.json."""
    summary = json.loads(
        (ROOT / "experiments" / "results" / "summary.json").read_text(encoding="utf-8"))
    page = (ROOT / "website" / "experiments.html").read_text(encoding="utf-8")
    for variant in summary["variants"]:
        name = variant["config"]
        rate = variant["success_rate"]
        rate_text = f"{rate * 100:.1f}%" if rate is not None else "undefined"
        assert name in page, f"variant {name} missing from the experiment page"
        assert rate_text in page, f"verified rate {rate_text} for {name} missing from the page"
        row = f'<td class="num">{variant["runs"]}</td><td class="num">{variant["successes"]}</td>'
        assert row in page, f"runs/pass cells for {name} missing from the page"
