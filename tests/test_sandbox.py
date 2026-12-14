"""Tests for the workspace sandbox: isolation, atomic writes, limits, cleanup."""

import gc
import os
from pathlib import Path

import pytest

from harness.sandbox import (
    DEFAULT_MAX_FILE_BYTES,
    SandboxViolation,
    WorkspaceSandbox,
    workspace_tools,
)


@pytest.fixture()
def sandbox(tmp_path):
    box = WorkspaceSandbox(root=tmp_path / "ws")
    yield box
    box.destroy()


# -- what a workspace contains ----------------------------------------------------------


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


def test_a_directory_cannot_be_written_over_or_deleted(sandbox):
    sandbox.write_file("notes/a.txt", "content")
    with pytest.raises(IsADirectoryError):
        sandbox.write_file("notes", "not a file")
    with pytest.raises(IsADirectoryError):
        sandbox.delete_file("notes")
    assert sandbox.snapshot() == {"notes/a.txt": "content"}


# -- atomic writes ----------------------------------------------------------------------


def test_a_successful_write_leaves_no_temporary_file_behind(sandbox):
    sandbox.write_file("a.txt", "first")
    sandbox.write_file("a.txt", "second")
    assert sandbox.list_files() == ["a.txt"]
    assert sandbox.read_file("a.txt") == "second"


def test_a_failed_write_keeps_the_previous_content(sandbox, monkeypatch):
    sandbox.write_file("a.txt", "old content")
    sandbox.write_file("keep.txt", "untouched")

    def interrupted(*args):
        raise OSError("disk full")

    monkeypatch.setattr(os, "replace", interrupted)
    with pytest.raises(OSError, match="disk full"):
        sandbox.write_file("a.txt", "new content")
    assert sandbox.read_file("a.txt") == "old content"
    assert sandbox.list_files() == ["a.txt", "keep.txt"]  # no half-written or temp file


def test_a_new_file_is_only_visible_once_it_is_complete(sandbox, monkeypatch):
    seen = []
    real_replace = os.replace

    def replace_while_reading(temp, target):
        seen.append(sorted(p.name for p in Path(target).parent.iterdir()))
        real_replace(temp, target)

    monkeypatch.setattr(os, "replace", replace_while_reading)
    sandbox.write_file("a.txt", "content")
    [entries] = seen
    # Just before the replace the directory holds only the temporary file.
    assert len(entries) == 1 and entries[0].startswith(".a.txt.")
    assert sandbox.list_files() == ["a.txt"]


# -- symbolic links ---------------------------------------------------------------------


def test_a_link_to_a_file_outside_the_workspace_is_never_followed(sandbox, tmp_path):
    secret = tmp_path / "secret.txt"
    secret.write_text("outside", encoding="utf-8")
    link = sandbox.root / "link.txt"
    try:
        link.symlink_to(secret)
    except OSError:  # no permission to create links on this platform
        pytest.skip("symbolic links are not available")
    assert sandbox.list_files() == []  # not presented as a workspace file
    with pytest.raises(SandboxViolation, match="symbolic links"):
        sandbox.read_file("link.txt")
    with pytest.raises(SandboxViolation, match="symbolic links"):
        sandbox.write_file("link.txt", "through the link")
    with pytest.raises(SandboxViolation, match="symbolic links"):
        sandbox.delete_file("link.txt")
    assert secret.read_text(encoding="utf-8") == "outside"


def test_a_link_that_points_back_into_the_workspace_is_refused_too(sandbox):
    sandbox.write_file("real.txt", "content")
    (sandbox.root / "alias.txt").symlink_to(sandbox.root / "real.txt")
    with pytest.raises(SandboxViolation, match="symbolic links"):
        sandbox.read_file("alias.txt")
    assert sandbox.list_files() == ["real.txt"]


def test_a_linked_directory_is_not_walked_into(sandbox, tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "secret.txt").write_text("outside", encoding="utf-8")
    sandbox.write_file("inside.txt", "content")
    (sandbox.root / "linked-dir").symlink_to(outside, target_is_directory=True)
    assert sandbox.list_files() == ["inside.txt"]


# -- size limits ------------------------------------------------------------------------


def test_a_file_over_the_per_file_limit_is_refused(sandbox):
    with pytest.raises(SandboxViolation, match="limit per file"):
        sandbox.write_file("big.txt", "x" * (DEFAULT_MAX_FILE_BYTES + 1))
    assert sandbox.list_files() == []


def test_a_file_that_exists_but_is_too_large_is_not_read(sandbox):
    (sandbox.root / "huge.txt").write_bytes(b"x" * (DEFAULT_MAX_FILE_BYTES + 1))
    with pytest.raises(SandboxViolation, match="larger than the limit per file"):
        sandbox.read_file("huge.txt")


def test_the_workspace_limit_counts_every_file_and_spares_the_old_content(sandbox):
    box = WorkspaceSandbox(sandbox.root / "limited", max_file_bytes=100, max_workspace_bytes=150)
    box.write_file("a.txt", "x" * 100)
    with pytest.raises(SandboxViolation, match="workspace would exceed"):
        box.write_file("b.txt", "y" * 100)
    assert box.snapshot() == {"a.txt": "x" * 100}
    assert box.used_bytes() == 100
    box.write_file("a.txt", "y" * 100)  # a replacement is charged for its own size only
    assert box.snapshot() == {"a.txt": "y" * 100}


# -- cleanup ----------------------------------------------------------------------------


def test_a_temporary_workspace_is_removed_when_the_sandbox_is_dropped():
    box = WorkspaceSandbox()
    root = box.root
    assert root.is_dir()
    del box
    gc.collect()
    assert not root.exists()


def test_a_temporary_workspace_is_removed_when_its_context_ends():
    with WorkspaceSandbox() as box:
        box.write_file("a.txt", "content")
        root = box.root
    assert not root.exists()


def test_destroy_removes_a_directory_the_sandbox_created(tmp_path):
    root = tmp_path / "ws"
    box = WorkspaceSandbox(root)
    box.write_file("a.txt", "content")
    assert box.destroy() is True
    assert not root.exists()


def test_destroy_keeps_a_directory_that_existed_before_the_sandbox(tmp_path):
    (tmp_path / "project").mkdir()
    (tmp_path / "project" / "work.txt").write_text("the learner's work", encoding="utf-8")
    box = WorkspaceSandbox(tmp_path / "project")
    assert box.destroy() is False  # not this sandbox's directory to remove
    assert (tmp_path / "project" / "work.txt").read_text(encoding="utf-8") == "the learner's work"
    assert box.destroy(force=True) is True
    assert not (tmp_path / "project").exists()


def test_workspace_tools_are_bound_to_sandbox():
    from harness.tools import ToolRegistry

    with WorkspaceSandbox() as sandbox:
        registry = ToolRegistry()
        for tool in workspace_tools(sandbox):
            registry.register(tool)
        assert registry.execute("write_file", {"path": "x.txt", "content": "hi"}).ok
        assert "hi" in registry.execute("read_file", {"path": "x.txt"}).render()
        assert "x.txt" in registry.execute("list_files", {}).render()
