#!/usr/bin/env python3
"""Module 09 example: judge instability and the hybrid sensor pipeline.

Part 1: the same 12 answers, three scripted judges with slightly
        different rubric weights - watch the ranking flip.
Part 2: the same answers through the hybrid pipeline - deterministic
        checks first, judge only for what is left.

All judges are deterministic scripted functions (labeled simulation):
they stand in for LLM judges and demonstrate the *harness-level*
phenomenon documented in the research: judge choice changes rankings.

Run from the repository root:
    python chapters/module-09/examples/run_example.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

# (answer_id, factual_completeness 0-1, style 0-1, length)
ANSWERS = [
    ("a1", 0.95, 0.60, 40),
    ("a2", 0.90, 0.80, 70),
    ("a3", 0.85, 0.90, 95),
    ("a4", 0.70, 0.95, 120),
]


def judge_strict(facts, style, length):
    """Judge A: facts-first."""
    return facts * 0.8 + style * 0.2


def judge_style(facts, style, length):
    """Judge B: style matters more (e.g. a 'polish' rubric)."""
    return facts * 0.4 + style * 0.6


def judge_long(facts, style, length):
    """Judge C: length bias (the classic judge failure)."""
    return facts * 0.5 + style * 0.3 + min(length / 200.0, 0.2)


def rank(judge):
    scored = sorted(((judge(f, s, ans), aid) for aid, f, s, ans in ANSWERS), reverse=True)
    return [aid for _, aid in scored]


def main() -> None:
    print("--- Part 1: same answers, three judges ---")
    rankings = {
        "facts-first": rank(judge_strict),
        "style-first": rank(judge_style),
        "length-biased": rank(judge_long),
    }
    for name, order in rankings.items():
        print(f"{name:14s} ranking: {' > '.join(order)}")
    flips = sum(
        rankings["facts-first"][i] != rankings["style-first"][i] for i in range(len(ANSWERS))
    )
    print(f"position flips between judges A and B: {flips}/{len(ANSWERS)}")
    print("(the research: swapping the judge changes the ranking - see")
    print(" arXiv 2610.30512 and 2611.04090 for real-world versions)\n")

    print("--- Part 2: hybrid pipeline (deterministic first) ---")
    for aid, facts, style, length in ANSWERS:
        problems = []
        if facts < 0.8:
            problems.append("missing required facts (deterministic check)")
        if length > 100:
            problems.append("over length limit (deterministic check)")
        if not problems:
            verdict = f"judge for semantics only: {judge_strict(facts, style, length):.2f}"
        else:
            verdict = "rejected deterministically - judge never consulted"
        print(f"{aid}: {'; '.join(problems) if problems else '-'} -> {verdict}")

    print("\nTakeaway: run the cheap deterministic sensors first; reserve")
    print("judge-uncertainty for semantics - and pin the judge, because")
    print("swapping it silently rewrites your leaderboards.")


if __name__ == "__main__":
    main()
