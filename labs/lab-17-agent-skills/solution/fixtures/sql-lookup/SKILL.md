# Skill: sql-lookup

First-party skill (authored by this repository).

## When to use
Query the analytics database when a task needs numeric facts (revenue,
signups, retention). Not for schema changes or writes.

## Instructions
Write read-only SELECT queries against the `analytics` schema. Permitted
columns: revenue, signups, retention. Always cite the query in the result.
Prefer narrow projections over `SELECT *`: name the columns you need so
the result set stays small and the intent stays legible. When a metric
needs a period comparison, compute it in the query rather than fetching
both periods and deriving it afterwards. Reject any task that asks for
columns outside the permitted set instead of guessing a substitute.
