"""Checkpoints: durable snapshots for interruption and resume.

A checkpoint captures everything needed to continue a run later: the
context window, session state, pending steps and the event-log path. On
resume, the agent continues from the last checkpoint instead of
restarting — the foundation of long-running agents (Modules 05, 13).
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Checkpoint:
    checkpoint_id: str
    task_id: str
    created_at: float
    context_messages: list[dict] = field(default_factory=list)
    system_prompt: str = ""
    scratch: str = ""
    pending_steps: list[str] = field(default_factory=list)
    status: str = "interrupted"
    note: str = ""

    def to_dict(self) -> dict:
        return {
            "checkpoint_id": self.checkpoint_id,
            "task_id": self.task_id,
            "created_at": self.created_at,
            "context_messages": self.context_messages,
            "system_prompt": self.system_prompt,
            "scratch": self.scratch,
            "pending_steps": self.pending_steps,
            "status": self.status,
            "note": self.note,
        }

    @classmethod
    def from_dict(cls, data: dict) -> Checkpoint:
        return cls(**data)


class CheckpointManager:
    """Saves checkpoints as JSON files in a directory; lists and loads them."""

    def __init__(self, directory: Path | str) -> None:
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)

    def save(self, checkpoint: Checkpoint) -> Path:
        path = self.directory / f"{checkpoint.checkpoint_id}.json"
        path.write_text(json.dumps(checkpoint.to_dict(), sort_keys=True, indent=2), encoding="utf-8")
        return path

    def load(self, checkpoint_id: str) -> Checkpoint:
        path = self.directory / f"{checkpoint_id}.json"
        if not path.exists():
            raise FileNotFoundError(f"no checkpoint '{checkpoint_id}' in {self.directory}")
        return Checkpoint.from_dict(json.loads(path.read_text(encoding="utf-8")))

    def latest(self) -> Checkpoint | None:
        """Most recently created checkpoint — the resume point after a crash."""
        checkpoints = self.list()
        return checkpoints[-1] if checkpoints else None

    def list(self) -> list[Checkpoint]:
        items = [
            Checkpoint.from_dict(json.loads(path.read_text(encoding="utf-8")))
            for path in sorted(self.directory.glob("*.json"))
        ]
        items.sort(key=lambda item: item.created_at)
        return items

    @staticmethod
    def make_id(task_id: str, sequence: int) -> str:
        return f"{task_id}-cp{sequence:03d}"

    def capture(self, *, task_id: str, sequence: int, context, session,
                note: str = "") -> Checkpoint:
        """Convenience: snapshot current context and session state."""
        return Checkpoint(
            checkpoint_id=self.make_id(task_id, sequence),
            task_id=task_id,
            created_at=time.time(),
            context_messages=list(context.history),
            system_prompt=context.system_prompt,
            scratch=context.scratch,
            pending_steps=list(getattr(session, "pending_steps", [])),
            status="interrupted",
            note=note,
        )
