"""Tests for the workspace sandbox: isolation and traversal blocking."""

import pytest

from harness.sandbox import SandboxViolation, WorkspaceSandbox, workspace_tools


@pytest.fixture()
def sandbox(tmp_path):
    box = WorkspaceSandbox(root=tmp_path / "ws")
    yield box
    box.destroy()


def test_write_and_read_roundtrip(sandbox):
    sandbox.write_file("notes/a.txt", "content")
    assert sandbox.read_file("notes/a.txt") == "content"


def test_path_traversal_is_blocked(sandbox):
    with pytest.raises(SandboxViolation):
        sandbox.write_file("../escape.txt", "nope")
    with pytest.raises(SandboxViolation):
        sandbox.read_file("../../etc/passwd")


def test_absolute_paths_outside_root_are_blocked(sandbox):
    with pytest.raises(SandboxViolation):
        sandbox.resolve("/etc/passwd")


def test_list_files_is_recursive_and_sorted(sandbox):
    sandbox.write_file("b.txt", "1")
    sandbox.write_file("a/c.txt", "2")
    assert sandbox.list_files() == ["a/c.txt", "b.txt"]


def test_snapshot_contains_all_files(sandbox):
    sandbox.write_file("one.txt", "1")
    sandbox.write_file("two.txt", "2")
    assert sandbox.snapshot() == {"one.txt": "1", "two.txt": "2"}


def test_delete_missing_file_is_reported_not_raised(sandbox):
    outcome = sandbox.delete_file("ghost.txt")
    assert outcome == {"deleted": None, "missing": "ghost.txt"}


def test_workspace_tools_are_bound_to_sandbox():
    from harness.tools import ToolRegistry

    sandbox = WorkspaceSandbox()
    try:
        registry = ToolRegistry()
        for tool in workspace_tools(sandbox):
            registry.register(tool)
        assert registry.execute("write_file", {"path": "x.txt", "content": "hi"}).ok
        assert "hi" in registry.execute("read_file", {"path": "x.txt"}).render()
        assert "x.txt" in registry.execute("list_files", {}).render()
    finally:
        sandbox.destroy()
