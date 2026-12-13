# Decisions

Architecture decision records. Irreversible or consequential choices are recorded here with context and consequences, so future contributors (human or agent) don't re-litigate silently.

Format: **ADR-NNN** — decision — status — context → consequences.

---

**ADR-001 — Standard library only for MiniHarness core** — *accepted*

Context: the runtime must run anywhere Python 3.10+ is installed, with zero install risk and full offline determinism.

Consequences: no pydantic at runtime (hand-rolled schema validation in `tools.py`), no framework dependency drift, slightly more code we own and must test. Optional integrations may live in clearly separated modules but nothing in the core import graph may require them.

---

**ADR-002 — Deterministic mock model as the default provider** — *accepted*

Context: teaching harness behavior requires reproducible traces; student machines must run everything without keys.

Consequences: all examples and tests use `MockModel` (scripted response sequences). Hosted adapters exist but are opt-in; no test ever requires a network call. Experiment results are deterministic-run-based and labeled accordingly.

---

**ADR-003 — Event-sourced state; JSONL event log as source of truth** — *accepted*

Context: replay, debugging, auditing and evaluation all need the same underlying record.

Consequences: `state.py` derives current state from the event log; checkpoints are snapshots plus event offsets. Slightly more indirection; big win: replay-based tests and the audit trail are one mechanism, not three.

---

**ADR-004 — Deny-by-default permission policy with an approval interface** — *accepted*

Context: security pedagogy fails if the teaching runtime itself is permissive.

Consequences: tools are unusable until policy allows them; every lab that needs a tool must declare its policy — mirroring production practice (and the least-privilege findings in our research base).

---

**ADR-005 — No third-party benchmark leaderboards in this repository** — *accepted*

Context: the mission demands no fabricated scores; a leaderboard of others' results invites stale numbers and apples-to-oranges comparisons.

Consequences: we run and publish our *own* controlled experiments with full method disclosure. Scores collected elsewhere are cited as of their retrieval date, or not at all.

---

**ADR-006 — One content registry (`data/curriculum.json`) as single source of truth** — *accepted*

Context: module metadata was at risk of diverging between README, roadmap, website nav and progress tracker.

Consequences: generators (website nav, roadmap tables) read the registry; a consistency test fails if the registry and the chapter directories disagree. Adding a module means editing one place plus the chapter files themselves.

---

**ADR-007 — Zero-build static website instead of Astro/Starlight** — *accepted*

Context: Astro+Starlight was the default candidate. But a Node toolchain adds a build step, lockfiles, CI fragility, and offline-unfriendly docs; this project's site is content-first with light interactivity.

Consequences: plain HTML/CSS/JS pages, generated JSON search index, `localStorage` progress. The Pages workflow deploys the `website/` directory directly. Revisit if the site grows beyond static-page patterns (e.g., real search ranking, i18n routing).

---

**ADR-008 — English-first content, i18n deferred** — *accepted*

Context: translation without native reviewers degrades quality (see walkinglabs' 16-language templates done by a large community).

Consequences: English-only for v1.0; internationalization listed in PROGRESS.md as a contribution opportunity, not a promise.

---

**ADR-009 — Commit protocol: one logical change per commit, pushed individually** — *accepted*

Context: the repository's history is a learning artifact — future readers should be able to replay its construction.

Consequences: no mega-commits; pushes happen one by one; history is never rewritten on `main`. CI protects `main` on every push.

---

**ADR-010 — Label every not-run thing NOT RUN** — *accepted*

Context: the mission forbids fabricating results; the temptation grows near deadline pressure.

Consequences: any experiment, evaluation or benchmark that could not run carries an explicit **NOT RUN** marker, the reason, and the exact reproduction command. Quality standards make this checkable.
