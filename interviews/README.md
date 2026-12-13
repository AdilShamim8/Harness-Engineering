# Interview preparation — agent & harness engineering

**Provenance system (mandatory).** Every item in this directory carries exactly one label:

- `VERIFIED PUBLIC INTERVIEW EXPERIENCE` — confirmed, publicly documented interview reports. We include none by default: we cannot verify claimed "real questions" and will not fabricate them.
- `DERIVED FROM PUBLIC JOB REQUIREMENTS` — written from publicly posted role descriptions (agent infrastructure / AI platform / FDE) we collected; reflects what employers ask for, not what they asked.
- `ORIGINAL PRACTICE QUESTION` — written for this course. **Original questions are never attributed to any company as real interview material.**

Job-requirement frequency observations are limited to the small public sample we reviewed (see the [evidence registry](../research/SOURCES.md) for what that covers) — treat them as directional, not statistical.

## Contents

| File | What | Items |
| --- | --- | --- |
| [question-bank.md](question-bank.md) | Question bank across 15 categories, with answer keys and difficulty | 150 questions |
| [coding-challenges.md](coding-challenges.md) | Runnable coding challenges (spec + acceptance criteria) | 25 challenges |
| [solutions/challenge_solutions.py](solutions/challenge_solutions.py) | Reference solutions | 25 functions |
| [test_challenges.py](test_challenges.py) | Executable tests for every solution (runnable offline) | 25 test groups |
| [system-design-cases.md](system-design-cases.md) | System-design cases with expected-answer skeletons | 15 cases |
| [take-homes.md](take-homes.md) | Take-home assignments with grading rubrics | 10 assignments |
| [mock-interviews.md](mock-interviews.md) | Complete simulated interview sessions | 10 sessions |

All coding challenges run offline with the repo's deterministic mock model: `pytest interviews/test_challenges.py`.

## Pathways by role level

| Level | Route |
| --- | --- |
| Junior | question-bank categories 1–5 (easy/medium) → challenges 1–10 → mock sessions 1–3 |
| Mid-level | all categories → challenges 1–15 + 21–25 → design cases 1–8 → mocks 4–7 |
| Senior | all categories + trade-off drills → all challenges → all design cases → mocks 8–10 |
| Research-oriented | categories 5, 9, 12, 14 → challenges 16–25 → design cases 11–15 → mock 10 |

## The five-part answer structure (taught in [Module 15](../chapters/module-15/lesson.md))

Requirement → options → decision + why → cost → re-decision trigger. Every model answer in this directory uses it; practice it out loud.

## Honest scope statement

This bank teaches harness engineering — the material of this course. It does **not** claim to be a comprehensive AI-interview corpus (ML theory, DSA drills and system-design-classics are out of scope by design). Original practice questions written 2026-12; sources for derived items: [research/SOURCES.md](../research/SOURCES.md).
