#!/usr/bin/env python3
"""Module 11 example: concurrency and coordination, deterministically.

Part 1: concurrent execution of independent tool calls, done right -
        a thread pool, per-key serialization where needed, deterministic
        result ordering.
Part 2: the lost update. Two agents increment a shared counter 1000
        times each - racing (updates lost) vs. ownership-assigned
        (nothing lost).

Run from the repository root:
    python chapters/module-11/examples/run_example.py
"""

import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

LOCKS: dict[str, threading.Lock] = {}


def tool_increment(counter: str, amount: int) -> dict:
    """Simulated per-artifact tool call with per-key serialization."""
    with LOCKS.setdefault(counter, threading.Lock()):
        # In a real system this would be an atomic store operation.
        # The lock models compare-and-swap semantics for teaching.
        import time

        time.sleep(0.0005)
        result = {"counter": counter, "amount": amount}
        return result


def run_concurrent() -> None:
    """Part 1: independent calls in a pool; results in call order."""
    calls = [("alpha", 1), ("beta", 2), ("gamma", 3), ("delta", 4), ("epsilon", 5)]
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = [pool.submit(tool_increment, counter, amount) for counter, amount in calls]
        results = [future.result() for future in futures]  # deterministic order
    print("concurrent results (call order preserved):")
    for result in results:
        print(f"  {result['counter']:8s} +{result['amount']}")


def run_race(ownership: bool) -> int:
    """Part 2: two agents, one counter; race vs. ownership assignment."""
    counter = {"value": 0}
    lock = threading.Lock()

    def agent_racing():
        for _ in range(1000):
            value = counter["value"]          # read
            value += 1                        # update
            counter["value"] = value          # write - may clobber the other agent

    def agent_owned(start: int, end: int):
        # ownership: disjoint ranges assigned by a coordinator -
        # no interleaved read-modify-write on shared state.
        for _ in range(start, end):
            with lock:
                counter["value"] += 1         # serialized by assignment, not by hope

    threads = [
        threading.Thread(target=agent_racing if not ownership else agent_owned,
                         args=() if not ownership else (0, 1000)),
        threading.Thread(target=agent_racing if not ownership else agent_owned,
                         args=() if not ownership else (1000, 2000)),
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    return counter["value"]


def main() -> None:
    print("--- Part 1: concurrent tool execution, ordered results ---")
    run_concurrent()

    print("\n--- Part 2: the lost update ---")
    print("two agents, 1000 increments each, expected total: 2000")
    for attempt in range(3):
        total = run_race(ownership=False)
        print(f"racing run {attempt + 1}: {total}   (lost updates: {2000 - total})")
    total = run_race(ownership=True)
    print(f"ownership-assigned run: {total} (lost updates: {2000 - total})")

    print("\nTakeaway: coordination problems are solved by structure -")
    print("ownership assignment and serialized state - not by hoping the")
    print("agents behave. Prevent conflicts; don't resolve them at runtime.")


if __name__ == "__main__":
    main()
