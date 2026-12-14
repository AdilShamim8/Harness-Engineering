"""A workspace whose file operations run inside a container.

:class:`harness.sandbox.WorkspaceSandbox` validates paths in the process that
runs the agent. That keeps lessons simple, and it is **not isolation**: the
process can still read the rest of the machine. This adapter hands each file
operation to a container runtime (Docker or Podman) instead. The path the
model chose is interpreted inside the container, where the only writable
directory is the workspace, the network is off, the root filesystem is
read-only, capabilities are dropped and memory is capped. Inside the
container the same :class:`WorkspaceSandbox` code runs, so the limits, the
refusal of symbolic links and atomic writes are the same as on the host.

This class is a thin adapter, not a sandbox of its own: it is exactly as
strong as the runtime's configuration below. Each operation starts a
container, so it is slow; use it where a tool call may run untrusted code,
not for the file tools of a lesson.

Status in this repository: the command it builds and its handling of results
are tested with a recorded runner. A run against a real container runtime is
**NOT RUN** in CI, which has no container runtime; that test runs only when
``MINIHARNESS_CONTAINER_TEST=1`` is set on a machine that has one.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
import weakref
from collections.abc import Callable
from pathlib import Path

from .sandbox import DEFAULT_MAX_FILE_BYTES, DEFAULT_MAX_WORKSPACE_BYTES

WORKSPACE_MOUNT = "/workspace"
SOURCE_MOUNT = "/harness"  # this package, read-only, so the same sandbox code runs inside
DEFAULT_IMAGE = "python:3.12-slim"
DEFAULT_RUNTIME = "docker"
RUN_TIMEOUT = 120  # seconds to wait for one operation

IN_CONTAINER = """
import json, sys
sys.path.insert(0, "/harness")
from harness.sandbox import WorkspaceSandbox
operation, arguments, limits = sys.argv[1], json.loads(sys.argv[2]), json.loads(sys.argv[3])
try:
    workspace = WorkspaceSandbox("/workspace", **limits)
    answer = {"ok": True, "value": getattr(workspace, operation)(*arguments)}
except Exception as err:
    answer = {"ok": False, "error": type(err).__name__ + ": " + str(err)}
print(json.dumps(answer))
"""


class ContainerWorkspace:
    """The four workspace file operations, each one run in a fresh container."""

    def __init__(self, image: str = DEFAULT_IMAGE, *, runtime: str = DEFAULT_RUNTIME,
                 root: Path | str | None = None, runner: Callable | None = None,
                 memory: str = "128m", max_file_bytes: int = DEFAULT_MAX_FILE_BYTES,
                 max_workspace_bytes: int = DEFAULT_MAX_WORKSPACE_BYTES) -> None:
        """``runner`` replaces :func:`subprocess.run` (for tests); the limits
        are the sandbox's limits and are applied inside the container."""
        if runner is None and shutil.which(runtime) is None:
            raise RuntimeError(f"container runtime {runtime!r} was not found on PATH")
        self.image = image
        self.runtime = runtime
        self.memory = memory
        self.limits = {"max_file_bytes": max_file_bytes, "max_workspace_bytes": max_workspace_bytes}
        self.source = Path(__file__).resolve().parent
        self._runner = runner if runner is not None else subprocess.run
        self._owned = root is None
        if root is None:
            # Like a sandbox's temporary root: removed when this object is collected.
            root = Path(tempfile.mkdtemp(prefix="miniharness-container-"))
            self._finalizer = weakref.finalize(self, shutil.rmtree, root, ignore_errors=True)
        else:
            self._finalizer = None
        self.root = Path(root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def command(self, operation: str, arguments: list) -> list[str]:
        """The full command line of one operation."""
        return [
            self.runtime, "run", "--rm",
            "--network", "none",
            "--read-only", "--tmpfs", "/tmp",
            "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
            "--memory", self.memory, "--pids-limit", "64",
            "--volume", f"{self.root}:{WORKSPACE_MOUNT}",
            "--volume", f"{self.source}:{SOURCE_MOUNT}:ro",
            "--workdir", WORKSPACE_MOUNT,
            self.image, "python", "-I", "-c", IN_CONTAINER,
            operation, json.dumps(arguments), json.dumps(self.limits),
        ]

    def _call(self, operation: str, *arguments) -> object:
        completed = self._runner(self.command(operation, list(arguments)), capture_output=True,
                                 text=True, timeout=RUN_TIMEOUT)
        if completed.returncode != 0:
            raise RuntimeError(f"the container runtime exited with code {completed.returncode}: "
                               f"{completed.stderr.strip()[:500]}")
        answer = json.loads(completed.stdout.strip().splitlines()[-1])
        if not answer["ok"]:
            raise RuntimeError(answer["error"])
        return answer["value"]

    def write_file(self, path: str, content: str) -> dict:
        return self._call("write_file", path, content)  # type: ignore[return-value]

    def read_file(self, path: str) -> str:
        return self._call("read_file", path)  # type: ignore[return-value]

    def list_files(self, subdirectory: str = ".") -> list[str]:
        return self._call("list_files", subdirectory)  # type: ignore[return-value]

    def delete_file(self, path: str) -> dict:
        return self._call("delete_file", path)  # type: ignore[return-value]

    def destroy(self) -> bool:
        """Remove the host directory, if this workspace created it."""
        if not self._owned:
            return False
        if self._finalizer is not None and self._finalizer.alive:
            self._finalizer.detach()
        shutil.rmtree(self.root, ignore_errors=True)
        return True

    def __enter__(self) -> ContainerWorkspace:
        return self

    def __exit__(self, *exc_info) -> None:
        self.destroy()
