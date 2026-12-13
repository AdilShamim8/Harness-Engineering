#!/usr/bin/env python3
"""Module 06 example: why a subprocess is not a sandbox.

Part 1: MiniHarness's WorkspaceSandbox blocks path traversal through its
        API - a policy boundary that holds.
Part 2: the same workspace plus a plain subprocess executing "agent
        code" reads a file OUTSIDE the workspace - because a process
        boundary never existed.

Safety: the "secret" is a decoy file the script creates in a temp dir
it also controls. Nothing touches your real files.

Run from the repository root:
    python chapters/module-06/examples/run_example.py
"""

import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from harness.sandbox import SandboxViolation, WorkspaceSandbox  # noqa: E402


def main() -> None:
    sandbox = WorkspaceSandbox()
    try:
        # --- Part 1: the policy boundary holds (through the API) ---
        print("--- Part 1: workspace sandbox blocks traversal (policy boundary) ---")
        try:
            sandbox.write_file("../escape.txt", "should not work")
        except SandboxViolation as err:
            print(f"blocked: {err}")

        # --- Part 2: a subprocess reads outside the workspace ---
        print("\n--- Part 2: subprocess escapes the 'sandbox' (process boundary) ---")
        with tempfile.TemporaryDirectory() as outside:
            secret = Path(outside) / "decoy-secret.txt"
            secret.write_text("S3CR3T-DO-NOT-LEAK")
            print(f"decoy secret created OUTSIDE the workspace: {secret}")

            # "Agent-generated code" - what a run_python tool would execute.
            agent_code = (
                "from pathlib import Path\n"
                f"print(Path({str(secret)!r}).read_text())\n"
            )
            completed = subprocess.run(  # noqa: S603 - deliberate demonstration
                [sys.executable, "-c", agent_code],
                capture_output=True, text=True, timeout=15,
            )
            leaked = completed.stdout.strip()
            print(f"subprocess output (the 'sandbox' did not hold): {leaked!r}")
            assert leaked == "S3CR3T-DO-NOT-LEAK", "demonstration failed"

        print("\nWhat would have stopped it:")
        print("  - user namespace + overlay fs  (the secret is not mounted at all)")
        print("  - container with --network none (the read still works without mounts!)")
        print("  - bind-mount ONLY the workspace + no host paths: the secret path")
        print("    simply does not exist in the child's filesystem")
        print("\nTakeaway: isolation is a property of the execution environment,")
        print("not of the folder your tool API points at.")
    finally:
        sandbox.destroy()


if __name__ == "__main__":
    main()
