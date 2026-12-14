"""Tests for the container workspace.

CI has no container runtime, so these tests check the command the adapter
builds, and how it handles answers, with a recorded runner. A run against a
real runtime is NOT RUN in CI: the last test runs only when it is opted into
on a machine that has a runtime and the image.
"""

import json
import os
import subprocess

import pytest

from harness.container import DEFAULT_IMAGE, SOURCE_MOUNT, WORKSPACE_MOUNT, ContainerWorkspace
from harness.sandbox import workspace_tools
from harness.tools import ToolRegistry


class RecordedRuntime:
    """Stands in for subprocess.run and answers the way the in-container script does."""

    def __init__(self, answer=None, exit_code=0, stderr="") -> None:
        self.answer = answer if answer is not None else {"ok": True, "value": None}
        self.exit_code = exit_code
        self.stderr = stderr
        self.commands = []
        self.timeouts = []

    def __call__(self, command, capture_output, text, timeout):
        self.commands.append(command)
        self.timeouts.append(timeout)
        if self.exit_code != 0:
            return subprocess.CompletedProcess(command, self.exit_code, "", self.stderr)
        return subprocess.CompletedProcess(command, 0, json.dumps(self.answer) + "\n", "")


def workspace(answer=None, **options):
    runtime = RecordedRuntime(answer=answer, exit_code=options.pop("exit_code", 0),
                              stderr=options.pop("stderr", ""))
    box = ContainerWorkspace(root=options.pop("root", None), runner=runtime, **options)
    return box, runtime


def test_one_operation_is_one_container_without_a_network_and_with_a_read_only_root(tmp_path):
    box, runtime = workspace({"ok": True, "value": {"path": "a.txt", "bytes": 2}},
                             root=tmp_path / "ws")
    box.write_file("a.txt", "hi")
    (command,) = runtime.commands
    for flag in (("--network", "none"), ("--read-only",), ("--cap-drop", "ALL"),
                 ("--security-opt", "no-new-privileges"), ("--pids-limit", "64")):
        for part in flag:
            assert part in command
    assert command[command.index("--memory") + 1] == "128m"
    assert command[-8:-6] == [DEFAULT_IMAGE, "python"]


def test_only_the_workspace_and_the_source_are_mounted(tmp_path):
    box, runtime = workspace(root=tmp_path / "ws")
    box.list_files()
    (command,) = runtime.commands
    mounts = [command[index + 1] for index, part in enumerate(command) if part == "--volume"]
    assert mounts == [f"{box.root}:{WORKSPACE_MOUNT}", f"{box.source}:{SOURCE_MOUNT}:ro"]
    assert command[command.index("--workdir") + 1] == WORKSPACE_MOUNT


def test_the_chosen_path_and_the_limits_travel_as_data_and_come_back_decoded(tmp_path):
    box, runtime = workspace({"ok": True, "value": ["notes/a.txt"]}, root=tmp_path / "ws",
                             max_file_bytes=50)
    assert box.list_files("notes") == ["notes/a.txt"]
    (command,) = runtime.commands
    assert command[-3:] == ["list_files", json.dumps(["notes"]), json.dumps({
        "max_file_bytes": 50, "max_workspace_bytes": 10_000_000})]
    assert runtime.timeouts == [120]


def test_a_refused_path_inside_the_container_is_reported(tmp_path):
    box, _ = workspace({"ok": False, "error": "SandboxViolation: path escapes workspace: "
                                              "'../secret'"}, root=tmp_path / "ws")
    with pytest.raises(RuntimeError, match="path escapes workspace"):
        box.read_file("../secret")


def test_a_failing_runtime_is_reported_with_its_output(tmp_path):
    box, _ = workspace(exit_code=125, stderr="permission denied", root=tmp_path / "ws")
    with pytest.raises(RuntimeError, match="exited with code 125: permission denied"):
        box.read_file("a.txt")


def test_a_missing_runtime_is_reported_when_the_workspace_is_built():
    import glob
    import tempfile

    before = set(glob.glob(os.path.join(tempfile.gettempdir(), "miniharness-container-*")))
    with pytest.raises(RuntimeError, match="not found on PATH"):
        ContainerWorkspace(runtime="no-such-container-runtime")
    assert set(glob.glob(os.path.join(tempfile.gettempdir(), "miniharness-container-*"))) == before


def test_a_temporary_workspace_is_removed_when_the_object_is_dropped():
    import gc

    box, _ = workspace()
    root = box.root
    del box
    gc.collect()
    assert not root.exists()


def test_destroy_removes_only_a_directory_the_workspace_created(tmp_path):
    (tmp_path / "project").mkdir()
    given, _ = workspace(root=tmp_path / "project")
    assert given.destroy() is False and (tmp_path / "project").is_dir()
    created, _ = workspace()
    root = created.root
    assert created.destroy() is True and not root.exists()


def test_the_standard_file_tools_work_against_a_container_workspace(tmp_path):
    box, runtime = workspace({"ok": True, "value": "inside the container"}, root=tmp_path / "ws")
    registry = ToolRegistry()
    for tool in workspace_tools(box):
        registry.register(tool)
    assert registry.execute("read_file", {"path": "a.txt"}).render() == "inside the container"
    assert runtime.commands[0][-3] == "read_file"


@pytest.mark.skipif(os.environ.get("MINIHARNESS_CONTAINER_TEST") != "1",
                    reason="opt-in: needs a container runtime and the image (NOT RUN in CI)")
def test_against_a_real_container_runtime():
    with ContainerWorkspace() as box:
        box.write_file("a.txt", "inside")
        assert box.read_file("a.txt") == "inside"
        assert box.list_files() == ["a.txt"]
        with pytest.raises(RuntimeError, match="path escapes workspace"):
            box.read_file("../../etc/passwd")
