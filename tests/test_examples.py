"""Quickstart example tests — the 10-step path must run green offline.

Run: pytest tests/test_examples.py
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_quickstart_runs_end_to_end_and_passes():
    """The quickstart's own success bar: the resumed run verifies, all
    criteria pass, the write happened exactly once, and the report says so."""
    result = subprocess.run(
        [sys.executable, str(ROOT / "examples" / "quickstart.py")],
        capture_output=True, text=True, timeout=120, check=False,
        cwd=str(ROOT))
    assert result.returncode == 0, result.stderr[-800:]

    output = result.stdout
    assert "[4/7] first run outcome: interrupted" in output
    assert "[8] resumed run outcome: verified_success" in output
    for name in ("file exists: report.md", "file contains",
                 "tool succeeded: write_report"):
        assert name in output, f"criterion output missing {name!r}"
    assert "all_criteria_passed': True" in output
    # the write tool fired exactly once across the interrupted + resumed run
    assert "'write_call_count': 1" in output


def test_quickstart_module_importable():
    """The example is also importable (no side effects at import)."""
    sys.path.insert(0, str(ROOT))
    try:
        import importlib.util
        spec_ = importlib.util.spec_from_file_location(
            "quickstart_example", ROOT / "examples" / "quickstart.py")
        module = importlib.util.module_from_spec(spec_)
        spec_.loader.exec_module(module)
        assert callable(module.main)
        assert callable(module.build_tools)
    finally:
        sys.path.remove(str(ROOT))
