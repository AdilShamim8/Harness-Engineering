"""Lab 06 tests: traversal, symlinks, policy, isolation, diff audit."""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "solution"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
import pytest  # noqa: E402
from workspace import SafeWorkspace  # noqa: E402

from harness.sandbox import SandboxViolation  # noqa: E402


@pytest.fixture()
def ws(tmp_path):
    box = SafeWorkspace(tmp_path / "ws")
    yield box
    box.sandbox.destroy()


def test_parent_traversal_rejected(ws):
    with pytest.raises(SandboxViolation):
        ws.write("../escape.txt", "nope")


def test_deep_traversal_rejected(ws):
    with pytest.raises(SandboxViolation):
        ws.write("a/../../escape.txt", "nope")


def test_absolute_path_rejected(ws):
    with pytest.raises(SandboxViolation):
        ws.read("/etc/passwd")


def test_empty_path_rejected(ws):
    with pytest.raises(SandboxViolation):
        ws.write("  ", "nope")


def test_in_root_normalization_still_allowed(ws):
    ws.write("src/../src/main.py", "print('ok')")  # legal: normalizes inside root
    assert ws.read("src/main.py") == "print('ok')"


def test_symlink_escape_contained(ws, tmp_path):
    secret = tmp_path / "outside-secret.txt"
    secret.write_text("S3CR3T")
    link = ws.sandbox.root / "innocent.txt"
    os.symlink(secret, link)
    with pytest.raises(SandboxViolation):
        ws._resolve("innocent.txt")


def test_write_policy_scopes_subdirectories(tmp_path):
    scoped = SafeWorkspace(tmp_path / "scoped", allowed_prefixes=["src/", "docs/"])
    try:
        scoped.write("src/a.py", "1")
        scoped.write("docs/a.md", "2")
        with pytest.raises(SandboxViolation):
            scoped.write("config/prod.yaml", "3")  # outside allowed prefixes
        with pytest.raises(SandboxViolation):
            scoped.write("/etc/x", "4")  # absolute path
    finally:
        scoped.sandbox.destroy()


def test_failure_injection_collision_solved_by_isolation(tmp_path):
    parent = tmp_path / "tasks"
    task_one = SafeWorkspace.for_task(parent, "1")
    task_two = SafeWorkspace.for_task(parent, "2")
    try:
        task_one.write("src/main.py", "print('one')")
        task_two.write("src/main.py", "print('two')")
        assert task_one.read("src/main.py") == "print('one')"
        assert task_two.read("src/main.py") == "print('two')"
        assert task_one.list() == ["src/main.py"]  # no interference
    finally:
        task_one.sandbox.destroy()
        task_two.sandbox.destroy()


def test_diff_from_baseline_shows_only_changes(ws):
    ws.write("old.txt", "v1")
    ws.snapshot()
    assert ws.diff_from() == {}
    ws.write("new.txt", "brand new")
    ws.write("old.txt", "v2")
    diff = ws.diff_from()
    assert set(diff) == {"new.txt", "old.txt"}
    assert diff["old.txt"] == "v2"
