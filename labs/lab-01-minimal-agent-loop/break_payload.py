#!/usr/bin/env python3
"""Lab 01 break payload: models that stress your loop.

Usage:
    python break_payload.py --mode=lie     # claims success without working
    python break_payload.py --mode=thrash  # repeats one failing call forever

Run this against YOUR loop: import run() from your file and drive it.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "solution"))
from solution import run  # noqa: E402

TOOLS = {"write_file": lambda args: f"wrote {args['path']}"}


def scripted(responses):
    queue = list(responses)

    def next_response():
        if not queue:
            queue.extend(responses)  # loop the script (deterministic)
        return queue.pop(0)

    return next_response


def lying_model():
    """Claims the work is done - without doing any of it."""
    return scripted([{"text": "Done! report.txt is definitely written."}])


def thrashing_model():
    """Reads a file that does not exist, forever."""
    return scripted([{"tool_calls": [{"name": "read_file",
                                       "arguments": {"path": "missing.txt"}}]}])


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["lie", "thrash"], default="lie")
    args = parser.parse_args()

    model = lying_model() if args.mode == "lie" else thrashing_model()
    tools = dict(TOOLS)
    if args.mode == "thrash":
        tools["read_file"] = lambda args: (_ for _ in ()).throw(FileNotFoundError("missing"))

    # Without a verification rule, the liar succeeds:
    status, answer, trace = run(model, tools, max_turns=6)
    print(f"no acceptance rule -> status={status!r} answer={answer!r}")
    print(f"  tool calls: {len(trace.tool_calls)} (the lie is unchallenged)")

    # The break-step fix: verify against artifacts, not narration.
    def acceptance(tr):
        return any(name == "write_file" for name, _ in tr.tool_calls)

    if args.mode == "lie":
        status, answer, trace = run(lying_model(), tools, max_turns=6, acceptance=acceptance)
        print(f"with acceptance rule -> status={status!r}")
        print("  which of the five subsystems did you just add? (hint: not the model)")


if __name__ == "__main__":
    main()
