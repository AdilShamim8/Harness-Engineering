"""Workspace sandboxing — teaching isolation, not a security boundary.

This adapter confines *file operations* to a workspace directory: path
traversal is blocked, symbolic links are refused instead of followed, and
all paths resolve inside the root. It also keeps the workspace well-behaved:
a write is atomic (an interrupted write leaves the previous content in
place), files and the workspace have size limits, and a sandbox removes
only a directory it created itself. It makes labs safe to run and easy to
inspect.

**What this is NOT:** an OS-level security sandbox. This is path validation
inside one Python process: the same process can still read the wider
filesystem, spawn processes and open sockets. Real isolation needs kernel
mechanisms (namespaces, seccomp, containers) — Module 06 shows the
difference and Module 08 assumes you understood it. Never run untrusted
model output outside a real sandbox.
"""

from __future__ import annotations

import os
import shutil
import tempfile
import weakref
from pathlib import Path

DEFAULT_MAX_FILE_BYTES = 1_000_000  # one tool result must not flood the context
DEFAULT_MAX_WORKSPACE_BYTES = 10_000_000


class SandboxViolation(PermissionError):
    """A tool tried to do something the workspace does not allow."""


class WorkspaceSandbox:
    """A rooted directory with traversal-proof path resolution.

    A sandbox created without ``root`` owns a temporary directory: the
    directory is removed by :meth:`destroy`, when the sandbox object is
    garbage-collected, and at interpreter exit. A directory passed in is
    never removed unless the sandbox created it or ``destroy(force=True)``
    says so.
    """

    def __init__(self, root: Path | str | None = None, *,
                 max_file_bytes: int = DEFAULT_MAX_FILE_BYTES,
                 max_workspace_bytes: int = DEFAULT_MAX_WORKSPACE_BYTES) -> None:
        self.max_file_bytes = max_file_bytes
        self.max_workspace_bytes = max_workspace_bytes
        if root is None:
            root = Path(tempfile.mkdtemp(prefix="miniharness-workspace-"))
            # Removed when this object is collected; never references the sandbox.
            self._finalizer = weakref.finalize(self, shutil.rmtree, root, ignore_errors=True)
            self._owned = True
        else:
            self._finalizer = None
            self._owned = not Path(root).exists()
        self.root = Path(root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    # -- path safety -------------------------------------------------------------

    def resolve(self, relative: str) -> Path:
        """The real path of ``relative`` inside the workspace.

        Refuses a path that leaves the root (``..`` or an absolute path) and
        a path whose last part is a symbolic link: a link is not followed,
        even when it points back into the workspace, so every entry of a
        workspace is a regular file that this adapter put there.
        """
        if os.path.islink(self.root / relative):
            raise SandboxViolation(f"symbolic links are not followed in the workspace: {relative!r}")
        try:
            candidate = (self.root / relative).resolve()
        except OSError as err:  # a loop of links, for example
            raise SandboxViolation(f"path cannot be resolved: {relative!r}") from err
        if not candidate.is_relative_to(self.root):
            raise SandboxViolation(f"path escapes workspace: {relative!r}")
        return candidate

    # -- file operations ----------------------------------------------------------

    def write_file(self, relative: str, content: str) -> dict:
        """Write atomically: the content goes to a temporary file beside the
        target, which then replaces it in one step. A reader never sees a
        half-written file, and a failed or interrupted write leaves the
        previous content in place (it may leave a ``.name.*.tmp`` file)."""
        path = self.resolve(relative)
        data = content.encode("utf-8")
        if len(data) > self.max_file_bytes:
            raise SandboxViolation(
                f"file is {len(data)} bytes; the limit per file is {self.max_file_bytes}")
        if self.used_bytes(excluding=path) + len(data) > self.max_workspace_bytes:
            raise SandboxViolation(
                f"the workspace would exceed its limit of {self.max_workspace_bytes} bytes")
        if path.is_dir():
            raise IsADirectoryError(f"cannot write a file over a directory: {relative}")
        path.parent.mkdir(parents=True, exist_ok=True)
        handle, temp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
        try:
            with os.fdopen(handle, "wb") as stream:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temp, path)
        except BaseException:
            Path(temp).unlink(missing_ok=True)
            raise
        return {"path": relative, "bytes": len(data)}

    def read_file(self, relative: str) -> str:
        path = self.resolve(relative)
        if not path.exists():
            raise FileNotFoundError(f"not in workspace: {relative}")
        if path.stat().st_size > self.max_file_bytes:
            raise SandboxViolation(
                f"file is larger than the limit per file ({self.max_file_bytes} bytes): {relative}")
        return path.read_text(encoding="utf-8")

    def list_files(self, subdirectory: str = ".") -> list[str]:
        """Every regular file under ``subdirectory``, sorted. Symbolic links
        are left out, and a linked directory is not walked into."""
        base = self.resolve(subdirectory)
        if not base.exists():
            return []
        files = []
        for directory, _subdirectories, names in os.walk(base, followlinks=False):
            files.extend(Path(directory, name) for name in names
                         if not os.path.islink(Path(directory, name)))
        return sorted(str(path.relative_to(self.root)) for path in files)

    def delete_file(self, relative: str) -> dict:
        path = self.resolve(relative)
        if path.is_dir():
            raise IsADirectoryError(f"cannot delete a directory: {relative}")
        if path.exists():
            path.unlink()
            return {"deleted": relative}
        return {"deleted": None, "missing": relative}

    def used_bytes(self, excluding: Path | None = None) -> int:
        """Total size of the regular files in the workspace, optionally
        without one file that is about to be replaced."""
        total = 0
        for relative in self.list_files():
            path = self.root / relative
            if excluding is None or path != excluding:
                total += path.stat().st_size
        return total

    def snapshot(self) -> dict[str, str]:
        """All files as {relative_path: content} — for verification and tests."""
        return {relative: self.read_file(relative) for relative in self.list_files()}

    def destroy(self, *, force: bool = False) -> bool:
        """Remove the workspace directory. Returns whether it was removed.

        A sandbox removes a directory only if it created that directory
        itself. A directory that existed before the sandbox was built on it
        (a learner's project folder, for example) is kept, unless the caller
        takes responsibility with ``force=True``.
        """
        if not self._owned and not force:
            return False
        if self._finalizer is not None and self._finalizer.alive:
            self._finalizer.detach()
        shutil.rmtree(self.root, ignore_errors=True)
        return True

    def __enter__(self) -> WorkspaceSandbox:
        return self

    def __exit__(self, *exc_info) -> None:
        self.destroy()


def workspace_tools(sandbox):
    """Build the standard file tools bound to a workspace (Module 04 style).

    Any object with the four file operations works: a :class:`WorkspaceSandbox`
    here, or a :class:`harness.container.ContainerWorkspace` that runs each of
    them inside a container.
    """
    from .tools import Tool  # local import to avoid cycles in docs examples

    return [
        Tool(
            name="read_file",
            description="Read a text file from the workspace.",
            input_schema={"path": {"type": "string", "required": True}},
            handler=lambda path: sandbox.read_file(path),
        ),
        Tool(
            name="write_file",
            description="Write (or overwrite) a text file in the workspace.",
            input_schema={
                "path": {"type": "string", "required": True},
                "content": {"type": "string", "required": True},
            },
            handler=lambda path, content: sandbox.write_file(path, content),
            idempotent=True,
            risky=False,
        ),
        Tool(
            name="list_files",
            description="List all files in the workspace (optionally under a subdirectory).",
            input_schema={"subdirectory": {"type": "string", "required": False}},
            handler=lambda subdirectory=".": sandbox.list_files(subdirectory),
        ),
        Tool(
            name="delete_file",
            description="Delete a file from the workspace.",
            input_schema={"path": {"type": "string", "required": True}},
            handler=lambda path: sandbox.delete_file(path),
            idempotent=True,
            risky=True,
        ),
    ]
