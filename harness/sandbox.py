"""Workspace sandboxing — teaching isolation, not a security boundary.

This adapter confines *file operations* to a workspace directory: path
traversal is blocked, and all paths resolve inside the root. It makes
labs safe to run and easy to inspect.

**What this is NOT:** an OS-level security sandbox. A Python process can
still read the wider filesystem, spawn processes and open sockets. Real
isolation needs kernel mechanisms (namespaces, seccomp, containers) —
Module 06 shows the difference and Module 08 assumes you understood it.
Never run untrusted model output outside a real sandbox.
"""

from __future__ import annotations

import shutil
from pathlib import Path


class SandboxViolation(PermissionError):
    """A tool tried to touch a path outside the workspace."""


class WorkspaceSandbox:
    """A rooted directory with traversal-proof path resolution."""

    def __init__(self, root: Path | str | None = None) -> None:
        if root is None:
            import tempfile

            root = Path(tempfile.mkdtemp(prefix="miniharness-workspace-"))
        self.root = Path(root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    # -- path safety -------------------------------------------------------------

    def resolve(self, relative: str) -> Path:
        candidate = (self.root / relative).resolve()
        if not candidate.is_relative_to(self.root):
            raise SandboxViolation(f"path escapes workspace: {relative!r}")
        return candidate

    # -- file operations ----------------------------------------------------------

    def write_file(self, relative: str, content: str) -> dict:
        path = self.resolve(relative)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return {"path": relative, "bytes": len(content.encode("utf-8"))}

    def read_file(self, relative: str) -> str:
        path = self.resolve(relative)
        if not path.exists():
            raise FileNotFoundError(f"not in workspace: {relative}")
        return path.read_text(encoding="utf-8")

    def list_files(self, subdirectory: str = ".") -> list[str]:
        base = self.resolve(subdirectory)
        if not base.exists():
            return []
        return sorted(
            str(path.relative_to(self.root)) for path in base.rglob("*") if path.is_file()
        )

    def delete_file(self, relative: str) -> dict:
        path = self.resolve(relative)
        if path.exists():
            path.unlink()
            return {"deleted": relative}
        return {"deleted": None, "missing": relative}

    def snapshot(self) -> dict[str, str]:
        """All files as {relative_path: content} — for verification and tests."""
        return {relative: self.read_file(relative) for relative in self.list_files()}

    def destroy(self) -> None:
        """Remove the workspace entirely (cleanup after tests)."""
        shutil.rmtree(self.root, ignore_errors=True)


def workspace_tools(sandbox: WorkspaceSandbox) -> list:
    """Build the standard file tools bound to a sandbox (Module 04 style)."""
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
