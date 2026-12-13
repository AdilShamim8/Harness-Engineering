"""Lab 11 tests: order determinism, per-key serialization, partial failure."""

import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "solution"))
from parallel import Call, ParallelExecutor  # noqa: E402


def test_results_are_in_call_order_not_completion_order():
    executor = ParallelExecutor(workers=4)
    calls = [
        Call(key=f"file-{index}", fn=lambda index=index: (time.sleep(0.02 * (5 - index)), index)[1])
        for index in range(5)
    ]
    results = executor.execute_parallel(calls)
    assert [result["result"] for result in results] == [0, 1, 2, 3, 4]


def test_identical_runs_produce_identical_results():
    def build_calls():
        return [Call(key=f"k{index}", fn=lambda index=index: index * 2) for index in range(8)]

    executor = ParallelExecutor(workers=4)
    assert executor.execute_parallel(build_calls()) == executor.execute_parallel(build_calls())


def test_per_key_serialization_prevents_lost_updates():
    counter = {"value": 0}
    lock_free = threading.Lock()  # simulates what happens WITHOUT per-key locks

    def unlocked_increment():
        value = counter["value"]
        time.sleep(0.0005)
        counter["value"] = value + 1
        return counter["value"]

    # The lost-update demonstration (no serialization): updates vanish.
    racing = [Call(key="shared", fn=unlocked_increment) for _ in range(50)]
    ParallelExecutor(workers=8).execute_parallel(
        [Call(key=f"pad{index}", fn=unlocked_increment) for index in range(0)]
    )
    counter["value"] = 0
    unsafeguarded = ParallelExecutor(workers=8)
    # run with distinct keys so no serialization applies -> races visible:
    unsafeguarded.execute_parallel([Call(key=f"x{index}", fn=unlocked_increment)
                                    for index in range(50)])
    lost = counter["value"] < 50
    assert lost, "race not demonstrated - widen the sleep window"

    # With per-key serialization, no updates are lost:
    counter["value"] = 0
    executor = ParallelExecutor(workers=8)
    executor.execute_parallel([Call(key="shared", fn=unlocked_increment) for _ in range(50)])
    assert counter["value"] == 50


def test_failures_do_not_sink_the_batch():
    executor = ParallelExecutor(workers=3)
    calls = [
        Call(key="a", fn=lambda: "fine"),
        Call(key="b", fn=lambda: 1 // 0),
        Call(key="c", fn=lambda: "also fine"),
    ]
    results = executor.execute_parallel(calls)
    assert results[0]["ok"] is True
    assert results[1]["ok"] is False and "ZeroDivisionError" in results[1]["error"]
    assert results[2]["ok"] is True
