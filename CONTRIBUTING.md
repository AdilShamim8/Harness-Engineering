# Contributing to Harness Engineering

Thank you for considering a contribution. This repository treats itself as an example of harness engineering: clear instructions, enforced constraints, automatic verification and actionable feedback. Contributions that respect that spirit are welcome.

## Ways to contribute

- **Fix or improve curriculum content** — corrections to technical errors, better examples, clearer explanations. Cite sources for factual claims.
- **Add labs, challenges or flashcards** — follow the existing formats exactly (each lab has problem, setup, tasks, solution, tests, failure injection, rubric).
- **Improve MiniHarness** — read [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) first; keep components pluggable and the offline mode fully functional.
- **Research verification** — verify sources, update [research/SOURCES.md](research/SOURCES.md) statuses, extend the evidence registry via the collectors.
- **Website** — pages are static HTML/CSS/JS with no build step; keep them responsive and accessible.

## Ground rules (the quality gate)

1. **No fabricated anything.** No invented benchmarks, citations, star counts, job postings or "interview experiences." Claims need a source or an explicit assumption label.
2. **Provenance labels are required** on all interview content (see [interviews/README.md](interviews/README.md)).
3. **Offline first.** The core (`harness/`, `labs/`, tests) must run with no API key. Network features go behind clearly named optional adapters.
4. **Deterministic by default.** Labs and examples that use the mock model must produce identical output on re-run.
5. **Tests accompany code.** A bug fix ships with a test that fails before the fix.
6. **Labels for synthetic data.** If it is a mock, fixture or simulation, say so in the content itself.

## Workflow

1. Fork, then create a branch from `main` (`git checkout -b my-change`).
2. Make one logical change per commit with a descriptive message.
3. Run the checks locally:

   ```bash
   pip install -e ".[dev]"
   pytest                      # unit + integration + link/metadata tests
   ruff check .                # lint
   ```

4. Open a pull request against `main` using the [PR template](.github/PULL_REQUEST_TEMPLATE.md).

CI runs the same suite on every PR; a red check means the change is not ready. If a check fails, its output states which file and line failed and how to fix it — treat CI messages as the harness's feedback to you.

## Commit messages

Use short, imperative subjects (`Add tool-result normalization to MiniHarness`, not `update`). Reference the issue number in the body when applicable.

## Reporting problems with content

Open an issue using the [content issue template](.github/ISSUE_TEMPLATE/content-correction.md) — include the file, the claim, and a source contradicting it. Factual corrections get priority.

## Licensing

By contributing, you agree your contributions are licensed under the [MIT License](LICENSE).
