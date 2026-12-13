#!/usr/bin/env python3
"""Module 04 example: the tool gauntlet — validation, taxonomy, adaptation.

Watch three calls through the full pipeline: a valid call, a schema
rejection with an actionable message, and a handler crash (transient),
plus a model that adapts from an error observation alone.

Run from the repository root:
    python chapters/module-04/examples/run_example.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from harness.tools import Tool, ToolRegistry  # noqa: E402

DOCS = {
    "harness.md": "The harness is everything except the model.",
    "agent.md": "Agent = model + loop.",
    "tools.md": "Tools are typed contracts.",
}


def search_docs(query: str, limit: int = 3) -> dict:
    """A well-behaved handler: hits = documents containing the query."""
    hits = [name for name, text in DOCS.items() if query.lower() in text.lower()][:limit]
    return {"hits": hits, "total": len(DOCS)}


def main() -> None:
    registry = ToolRegistry()
    registry.register(Tool(
        name="search_docs",
        description="Search the documentation. Use for finding concepts by keyword.",
        input_schema={
            "query": {"type": "string", "required": True},
            "limit": {"type": "int", "required": False},
        },
        handler=search_docs,
    ))

    print("--- 1. valid call ---")
    result = registry.execute("search_docs", {"query": "harness"})
    print(f"ok={result.ok} output={result.render()}")

    print("\n--- 2. schema violation (permanent, model-actionable) ---")
    result = registry.execute("search_docs", {"query": "agent", "limit": "many"})
    print(f"ok={result.ok}")
    print(f"observation the model receives: {result.render()}")
    print("-> the model can fix the call from this message alone")

    print("\n--- 3. handler crash (transient, retry territory) ---")
    registry.register(Tool(
        name="boom",
        description="A handler that crashes.",
        input_schema={"x": {"type": "int", "required": True}},
        handler=lambda x: 1 // 0,  # ZeroDivisionError
    ))
    try:
        registry.execute("boom", {"x": 1})
    except Exception as err:  # noqa: BLE001 - demonstrating the taxonomy
        print(f"raised for retry gauntlet: {type(err).__name__}: {err}")
    print("-> transient failures raise; the retry controller decides (Module 02/07)")

    print("\n--- 4. unknown tool vs. schema failure (taxonomy) ---")
    unknown = registry.execute("not_a_tool", {})
    print(f"unknown tool: ok={unknown.ok} error={unknown.error[:60]}...")
    print("-> permanent, but a different message: routing differs")

    print("\nTakeaway: typed schemas turn model mistakes into one-step,")
    print("deterministic corrections — the loop closes without a human.")


if __name__ == "__main__":
    main()
