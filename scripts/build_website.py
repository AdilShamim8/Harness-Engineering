#!/usr/bin/env python3
"""Build the static learning website into website/.

Zero-build-step output (ADR-007): this generator produces plain HTML/CSS/JS
that GitHub Pages serves directly. Regenerate with:
    python scripts/build_website.py

The site is self-contained: curriculum data is read from data/curriculum.json
and flashcards are copied from flashcards/ into website/data/ at build time
(Pages deploys only website/).
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "website"

PAGES = [
    ("index.html", "Home", "Harness Engineering — build reliable AI agents"),
    ("start-here.html", "Start here", "Where to begin"),
    ("roadmap.html", "Roadmap", "The 15-module curriculum"),
    ("build.html", "Build MiniHarness", "The reference runtime"),
    ("labs.html", "Labs", "16 hands-on labs"),
    ("experiments.html", "Experiments", "Same model, different harness"),
    ("case-studies.html", "Architectures", "10 real systems compared"),
    ("interviews.html", "Interview prep", "150 questions, 25 challenges, 10 mocks"),
    ("flashcards.html", "Flashcards", "200-card spaced repetition"),
    ("glossary.html", "Glossary", "The vocabulary"),
    ("contribute.html", "Contribute", "How to help"),
]


def load_curriculum() -> dict:
    return json.loads((ROOT / "data" / "curriculum.json").read_text(encoding="utf-8"))


def nav(active: str) -> str:
    items = []
    for filename, label, _ in PAGES:
        current = ' aria-current="page"' if filename == active else ""
        items.append(f'<a href="{filename}"{current}>{label}</a>')
    return "\n".join(items)


def page(filename: str, title: str, description: str, body: str, extra_head: str = "") -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} — Harness Engineering</title>
<meta name="description" content="{description}">
<link rel="stylesheet" href="css/style.css">
{extra_head}
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="site-header">
  <a class="brand" href="index.html">Harness<span>Engineering</span></a>
  <nav>{nav(filename)}</nav>
  <button id="theme-toggle" type="button" aria-label="Toggle dark mode">◐</button>
</header>
<main id="main" class="wrap">
{body}
</main>
<footer class="site-footer">
  <p>An open-source handbook, roadmap and research laboratory ·
     <a href="https://github.com/AdilShamim8/Harness-Engineering">GitHub</a> ·
     MIT license · offline, deterministic by design</p>
</footer>
<script src="js/main.js"></script>
</body>
</html>"""


def module_card(module: dict) -> str:
    number = f"{module['number']:02d}"
    return f"""<a class="card module level-{module['level']}" href="https://github.com/AdilShamim8/Harness-Engineering/blob/main/chapters/{module['id']}/lesson.md">
  <span class="module-number">{number}</span>
  <span class="module-title">{module['title']}</span>
  <span class="module-question">{module['core_question']}</span>
  <span class="module-meta">Level {module['level']} · ~{module['effort_hours']} h ·
    <code>{module['lab'].split('/')[-1]}</code></span>
</a>"""


def build_pages() -> None:
    curriculum = load_curriculum()
    levels = {1: "Foundations", 2: "Core engineering", 3: "Production engineering",
             4: "Advanced engineering"}

    # --- index ---------------------------------------------------------------
    hero = """
<section class="hero">
  <h1>A model can reason.<br>A harness makes its work reliable.</h1>
  <p class="tagline">The free, open-source learning ecosystem for AI harness engineering —
  the discipline of building the runtime around the model. <strong>Agent = Model + Harness.</strong></p>
  <div class="cta-row">
    <a class="cta" href="start-here.html">Start here</a>
    <a class="cta secondary" href="roadmap.html">The curriculum</a>
    <a class="cta secondary" href="simulator.html">Try the loop simulator</a>
  </div>
</section>
<section aria-labelledby="h-subsys">
  <h2 id="h-subsys">The five subsystems you will build</h2>
  <div class="grid-5">
    <div class="mini"><b>Instructions</b><span>what it knows</span></div>
    <div class="mini"><b>State</b><span>what it remembers</span></div>
    <div class="mini"><b>Verification</b><span>what "done" means</span></div>
    <div class="mini"><b>Scope</b><span>what it may touch</span></div>
    <div class="mini"><b>Lifecycle</b><span>how work survives</span></div>
  </div>
</section>
<section aria-labelledby="h-loop">
  <h2 id="h-loop">Read → Do → Break → Perform → Review</h2>
  <p>Every concept is built, then deliberately broken, then measured under pressure —
  because harness engineering is failure engineering. The whole curriculum runs offline
  with a deterministic mock model: <strong>no API key, no GPU, no cost</strong>.</p>
</section>
"""
    (WEB / "index.html").write_text(page("index.html", "Home", "Learn the discipline", hero), encoding="utf-8")

    # --- roadmap ---------------------------------------------------------------
    sections = []
    for level_id in (1, 2, 3, 4):
        modules = [m for m in curriculum["modules"] if m["level"] == level_id]
        cards = "\n".join(module_card(m) for m in modules)
        sections.append(f"""
<h2>Level {level_id} — {levels[level_id]}</h2>
<div class="module-grid">
{cards}
</div>""")
    body = f"""
<h1>Curriculum roadmap</h1>
<p>{len(curriculum['modules'])} modules across 4 levels, ~96 hours with labs.
Each module: lesson, runnable example, quiz, interview prep, lab.
Follow a <a href="https://github.com/AdilShamim8/Harness-Engineering/blob/main/paths/README.md">role path</a>
or a 30/60/90-day schedule.</p>
{''.join(sections)}
"""
    (WEB / "roadmap.html").write_text(page("roadmap.html", "Roadmap", "The curriculum", body), encoding="utf-8")

    # --- static informational pages --------------------------------------------
    static_bodies = {
        "start-here.html": ("""<h1>Start here</h1>
<p><strong>New to agents?</strong> You need basic Python reading skills, that's all.
Begin with Module 01, run the demo, and build the loop yourself in Lab 01.</p>
<ol class="steps">
  <li>Read <a href="https://github.com/AdilShamim8/Harness-Engineering/blob/main/chapters/module-01/lesson.md">Module 01 — Fundamentals</a> (~4 h)</li>
  <li>Run the offline demo: <code>python -m harness.cli demo</code></li>
  <li>Build the loop yourself in <a href="https://github.com/AdilShamim8/Harness-Engineering/blob/main/labs/lab-01-minimal-agent-loop/README.md">Lab 01</a> — including the break step</li>
  <li>Take the <a href="flashcards.html">flashcards</a> level-1 deck</li>
</ol>
<p><strong>Coming from backend / ML / FDE?</strong> There is a path for your background —
see the <a href="https://github.com/AdilShamim8/Harness-Engineering/blob/main/paths/README.md">learning paths</a>.</p>"""),
        "build.html": ("""<h1>Build MiniHarness</h1>
<p>MiniHarness is the reference agent runtime: 20 components, standard library only,
deterministic mock model, fully offline.</p>
<pre><code>git clone https://github.com/AdilShamim8/Harness-Engineering.git
cd Harness-Engineering
python -m harness.cli demo   # run the agent end to end, no API key
pip install -e ".[dev]" &amp;&amp; pytest</code></pre>
<p>Components map to modules: providers (02), context (03), tools+permissions (04, 08),
state+checkpoints (05), sandbox (06), planner/executor/retry (07), verify (09),
events/replay (10), accounting (12), inventory (13), evalrun (14).
Read <a href="https://github.com/AdilShamim8/Harness-Engineering/blob/main/docs/ARCHITECTURE.md">the architecture doc</a>.</p>"""),
        "labs.html": ("""<h1>Labs</h1>
<p>16 progressive labs, each with problem, setup, tasks, a mandatory <em>break step</em>,
failure injection, and a rubric. Solutions and tests are included — attempt first.</p>
<p>Highlights: build the loop (01), typed tools vs injection (02), permissions and pivots (03, 13),
compaction with ledger (04), crash-and-resume (05), sandbox escapes (06), retry gauntlet (07),
trace diagnosis (08, 15), the liar zoo (09), session handoff (10), concurrency (11),
routing economics (12), coordination with epochs (14), regression eval (16).</p>
<p>Run any lab's tests: <code>pytest labs/lab-01-minimal-agent-loop</code></p>"""),
        "experiments.html": ("""<h1>Same model, different harness</h1>
<p>The flagship experiment: five harness configurations (A minimal → E combined) run
identical scripted tasks. <strong>Executed result:</strong> the minimal loop reports
<em>100%</em> success — it accepts the scripted liar's claim — while every verified
harness reports 50%, catching exactly the dishonest task. The drop is honesty, not degradation.</p>
<table class="data">
<tr><th>Config</th><th>Runs</th><th>Pass</th><th>Rate</th></tr>
<tr><td>A — minimal</td><td>6</td><td>6</td><td>100.0%</td></tr>
<tr><td>B — context</td><td>6</td><td>3</td><td>50.0%</td></tr>
<tr><td>C — state</td><td>6</td><td>3</td><td>50.0%</td></tr>
<tr><td>D — verify</td><td>6</td><td>3</td><td>50.0%</td></tr>
<tr><td>E — combined</td><td>6</td><td>3</td><td>50.0%</td></tr>
</table>
<p><strong>Labels:</strong> offline, deterministic mock model, synthetic tasks — a method
demonstration, not a frontier-model benchmark. The hosted-model extension is documented
as <strong>NOT RUN</strong> with reproduction commands.
<a href="https://github.com/AdilShamim8/Harness-Engineering/blob/main/experiments/report.md">Read the full report</a>
(raw per-trial data included).</p>"""),
        "case-studies.html": ("""<h1>Frontier architectures</h1>
<p>Ten open-source agent systems studied through a harness lens, with metadata observed
2026-12-13: Codex, Claude Code, OpenHands, Gemini CLI, Goose, Aider, SWE-agent, Pydantic AI,
LangGraph, and the OpenAI Agents SDK.</p>
<p>Convergences everyone ships: typed tools, repo-instruction files, git-based audit,
session resumption, gates around risky actions. Divergences: where verification lives,
single vs choreographed agents, default vs opt-in isolation.</p>
<p>Read them all in the
<a href="https://github.com/AdilShamim8/Harness-Engineering/blob/main/case-studies/README.md">case studies directory</a> —
each study: problem, harness lens, trade-offs, and what this course borrows.</p>"""),
        "interviews.html": ("""<h1>Interview preparation</h1>
<p>Everything provenance-labeled — original questions are never attributed to companies.</p>
<ul class="stats">
  <li><b>150</b> questions across 15 categories</li>
  <li><b>25</b> runnable coding challenges (tests included)</li>
  <li><b>15</b> system-design cases</li>
  <li><b>10</b> take-home assignments with rubrics</li>
  <li><b>10</b> complete mock interview sessions</li>
</ul>
<p>The five-part answer structure (requirement → options → decision+why → cost → flip) is
the drill; the mock sessions are the practice loop.
<a href="https://github.com/AdilShamim8/Harness-Engineering/blob/main/interviews/README.md">Open the interview directory</a>.</p>"""),
        "glossary.html": ("""<h1>Glossary</h1>
<p>The working vocabulary of harness engineering — from <em>agent legibility</em> to
<em>compaction laundering</em> to <em>premature victory</em>.</p>
<p>Full definitions with source links live in the
<a href="https://github.com/AdilShamim8/Harness-Engineering/blob/main/GLOSSARY.md">repository glossary</a>.
Quick disambiguation: <strong>prompt engineering</strong> optimizes one input ·
<strong>context engineering</strong> one call · <strong>harness engineering</strong> one task ·
<strong>agent engineering</strong> one product · <strong>AI system design</strong> the whole system.</p>"""),
        "contribute.html": ("""<h1>Contribute</h1>
<p>The quality gate is short and checkable: no fabricated anything; provenance labels on
interview content; offline-first core; tests accompany code; synthetic data labeled.</p>
<ol class="steps">
  <li>Fork, branch, one logical change per commit</li>
  <li><code>pip install -e ".[dev]" &amp;&amp; pytest &amp;&amp; ruff check .</code></li>
  <li>Open a PR — CI runs the same suite</li>
</ol>
<p>Good first issues: verify sources in the evidence registry, extend flashcards,
translate (i18n needs native reviewers — machine dumps not accepted).
Read <a href="https://github.com/AdilShamim8/Harness-Engineering/blob/main/CONTRIBUTING.md">CONTRIBUTING.md</a>.</p>"""),
    }
    for filename, body in static_bodies.items():
        title = dict((p[0], p[1]) for p in PAGES)[filename]
        (WEB / filename).write_text(page(filename, title, title, body), encoding="utf-8")


def build_simulator_page() -> None:
    body = """<h1>Agent loop simulator</h1>
<p>A deterministic, hand-written model of the agent loop — no model calls, no network,
nothing executes your input. Step through turns and watch context, tool calls, and
budgets interact. This is the Module 02 loop, in JavaScript.</p>
<div class="sim">
  <div class="sim-controls">
    <button id="sim-step" type="button">Step turn</button>
    <button id="sim-run" type="button">Run to end</button>
    <button id="sim-reset" type="button">Reset</button>
    <span id="sim-status" class="sim-status">idle</span>
  </div>
  <ol id="sim-trace" class="sim-trace" aria-live="polite"></ol>
</div>
<p>Notice: the failing call repeats (loop pathology), the turn budget stops it, and the
final answer is refused by verification because the artifact never existed. All three
are harness decisions. <a href="https://github.com/AdilShamim8/Harness-Engineering/blob/main/chapters/module-02/lesson.md">Read Module 02</a>.</p>"""
    (WEB / "simulator.html").write_text(
        page("simulator.html", "Simulator", "Agent loop simulator", body,
             '<script src="js/simulator.js" defer></script>'), encoding="utf-8")


def build_flashcards_page() -> None:
    body = """<h1>Flashcards</h1>
<p>200 cards in four decks (50 each, one per course level). Space flips a card; arrows
navigate; progress is saved locally in your browser. Data ships with the site.</p>
<div class="flash">
  <div class="flash-controls">
    <select id="deck-select" aria-label="Choose deck">
      <option value="level-1-foundations">Level 1 — Foundations</option>
      <option value="level-2-core">Level 2 — Core engineering</option>
      <option value="level-3-production">Level 3 — Production</option>
      <option value="level-4-advanced">Level 4 — Advanced</option>
    </select>
    <span id="deck-progress" class="sim-status"></span>
  </div>
  <button id="flash-card" class="flash-card" type="button">
    <span id="flash-front"></span>
  </button>
  <div class="flash-controls">
    <button id="flash-prev" type="button">← Prev</button>
    <button id="flash-flip" type="button">Flip (space)</button>
    <button id="flash-next" type="button">Next →</button>
  </div>
</div>"""
    (WEB / "flashcards.html").write_text(
        page("flashcards.html", "Flashcards", "Spaced repetition", body,
             '<script src="js/flashcards.js" defer></script>'), encoding="utf-8")


def build_assets() -> None:
    (WEB / "css").mkdir(parents=True, exist_ok=True)
    (WEB / "js").mkdir(parents=True, exist_ok=True)
    (WEB / "data").mkdir(parents=True, exist_ok=True)
    for deck in sorted((ROOT / "flashcards").glob("*.json")):
        shutil.copy(deck, WEB / "data" / deck.name)


def main() -> None:
    WEB.mkdir(exist_ok=True)
    build_pages()
    build_simulator_page()
    build_flashcards_page()
    build_assets()
    generated = sorted(p.relative_to(WEB) for p in WEB.rglob("*") if p.is_file())
    print(f"website generated: {len(generated)} files")
    for path in generated:
        print(f"  {path}")


if __name__ == "__main__":
    main()
