"""Lab 11 reference solution: bounded parallel execution, deterministic order."""

from __future__ import annotations

import threading
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass


@dataclass
class Call:
    key: str
    fn: object  # callable -> result


class ParallelExecutor:
    def __init__(self, workers: int = 4) -> None:
        self.workers = workers
        self._locks: dict[str, threading.Lock] = {}
        self._locks_guard = threading.Lock()

    def _lock_for(self, key: str) -> threading.Lock:
        with self._locks_guard:
            if key not in self._locks:
                self._locks[key] = threading.Lock()
        return self._locks[key]

    def execute_parallel(self, calls: list[Call]) -> list[dict]:
        """Run calls concurrently; shared-key calls serialize; results in call order."""

        def run(call: Call) -> dict:
            with self._lock_for(call.key):
                try:
                    return {"ok": True, "result": call.fn()}
                except Exception as err:  # noqa: BLE001 - isolated failures
                    return {"ok": False, "error": f"{type(err).__name__}: {err}"}

        with ThreadPoolExecutor(max_workers=self.workers) as pool:
            futures = [pool.submit(run, call) for call in calls]
            return [future.result() for future in futures]  # call order preserved
