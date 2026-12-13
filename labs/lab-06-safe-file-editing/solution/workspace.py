"""Lab 06 reference solution: traversal-proof workspace + policy + isolation."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from harness.sandbox import SandboxViolation, WorkspaceSandbox  # noqa: E402


class SafeWorkspace:
    """WorkspaceSandbox + write policy + symlink containment + diff audit."""

    def __init__(self, root, allowed_prefixes: list[str] | None = None) -> None:
        self.sandbox = WorkspaceSandbox(root=root)
        self.allowed_prefixes = allowed_prefixes  # None = anywhere inside root
        self._baseline: dict[str, str] = {}

    # -- boundary ----------------------------------------------------------------

    def _resolve(self, relative: str) -> Path:
        """Traversal-proof, symlink-containment resolution (may raise)."""
        if not relative or relative.strip() == "":
            raise SandboxViolation("empty path")
        resolved = self.sandbox.resolve(relative)  # blocks ../ and absolute escapes
        # Symlink containment: every component must stay under the root.
        root = self.sandbox.root
        current = root
        parts = Path(relative.replace("\\", "/")).parts
        for part in parts:
            current = current / part
            if current.is_symlink():
                target = current.resolve()
                if not target.is_relative_to(root):
                    raise SandboxViolation(f"symlink escapes workspace: {relative!r}")
        return resolved

    def _check_policy(self, relative: str) -> None:
        if self.allowed_prefixes is None:
            return
        if not any(relative.startswith(prefix) for prefix in self.allowed_prefixes):
            raise SandboxViolation(
                f"path {relative!r} outside allowed prefixes {self.allowed_prefixes}"
            )

    # -- operations -----------------------------------------------------------------

    def write(self, relative: str, content: str) -> None:
        self._check_policy(relative)
        self._resolve(relative)
        self.sandbox.write_file(relative, content)

    def read(self, relative: str) -> str:
        return self.sandbox.read_file(relative)

    def list(self) -> list[str]:
        return self.sandbox.list_files()

    def delete(self, relative: str) -> None:
        self._check_policy(relative)
        self._resolve(relative)
        self.sandbox.delete_file(relative)

    # -- audit ---------------------------------------------------------------------

    def snapshot(self) -> dict[str, str]:
        self._baseline = self.sandbox.snapshot()
        return dict(self._baseline)

    def diff_from(self) -> dict[str, str]:
        """Files added or modified since the last snapshot."""
        current = self.sandbox.snapshot()
        return {
            path: content
            for path, content in current.items()
            if self._baseline.get(path) != content
        }

    # -- isolation -------------------------------------------------------------------

    @classmethod
    def for_task(cls, parent, task_id: str, **kwargs) -> "SafeWorkspace":
        return cls(Path(parent) / f"task-{task_id}", **kwargs)
