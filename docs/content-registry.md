# Content registry

`data/curriculum.json` is the single structured source of truth for module metadata (ADR-006). Website navigation, roadmap tables and progress tracking all derive from it — nobody updates module lists in two places.

## Schema

```json
{
  "modules": [
    {
      "id": "module-01",
      "number": 1,
      "level": 1,
      "title": "Harness engineering fundamentals",
      "directory": "chapters/module-01",
      "core_question": "…",
      "effort_hours": 4,
      "lab": "labs/lab-01-minimal-agent-loop",
      "topics": ["…"]
    }
  ],
  "paths": [
    {
      "id": "beginner",
      "title": "Beginner path",
      "file": "paths/beginner.md",
      "modules": ["module-01", "module-02"]
    }
  ]
}
```

## Consumers

| Consumer | Uses |
| --- | --- |
| `ROADMAP.md` level tables | module numbers, titles, effort |
| `website/` navigation & handbook page | order, titles, directories, levels |
| `tests/test_links.py` | consistency: every registered module directory must exist with `lesson.md`, `quiz.md`, `interview-prep.md`; every existing chapter directory must be registered |
| `PROGRESS.md` checklist | module list |

## Rules

1. Adding a module = add chapter files + one registry entry. The consistency test catches omissions in both directions.
2. Never edit module lists by hand in consumers; regenerate or align from the registry.
3. IDs are stable (`module-01` … `module-15`) and never recycled after deletion.
