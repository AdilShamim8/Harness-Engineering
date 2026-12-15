#!/usr/bin/env python3
"""Build the static learning website into website/.

Zero-build-step output (ADR-007): plain HTML/CSS/JS served directly by
GitHub Pages. Regenerate with:  python scripts/build_website.py

Design notes (ADR-007): one stylesheet, no build tooling, no theme
toggle (dark mode follows the system preference), no marketing chrome.
Flashcard data is copied from flashcards/ into website/data/.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "website"
REPO = "https://github.com/AdilShamim8/Harness-Engineering/blob/main"
REPO_TREE = "https://github.com/AdilShamim8/Harness-Engineering/tree/main"

NAV = [
    ("index.html", "Home"),
    ("roadmap.html", "Roadmap"),
    ("labs.html", "Labs"),
    ("experiments.html", "Experiments"),
    ("interviews.html", "Interviews"),
    ("flashcards.html", "Flashcards"),
    ("simulator.html", "Simulator"),
]


def load_curriculum() -> dict:
    return json.loads((ROOT / "data" / "curriculum.json").read_text(encoding="utf-8"))


def layout(active: str, title: str, body: str, extra_head: str = "") -> str:
    links = " · ".join(
        '<a href="{}"{}>{}</a>'.format(href,
                                       ' aria-current="page"' if href == active else "",
                                       label)
        for href, label in NAV
    )
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} — Harness Engineering</title>
<link rel="stylesheet" href="css/style.css">
{extra_head}
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header>
  <p class="site"><a href="index.html">Harness Engineering</a></p>
  <nav><p>{links}</p></nav>
</header>
<main id="main">
{body}
</main>
<footer>
  <p><a href="https://github.com/AdilShamim8/Harness-Engineering">Source on GitHub</a> · MIT license · runs offline, no tracking.</p>
</footer>
</body>
</html>"""


def module_rows(curriculum: dict) -> str:
    rows = []
    for m in curriculum["modules"]:
        lesson = f"{REPO}/chapters/{m['directory']}/lesson.md"
        lab_link = f"{REPO_TREE}/{ '/'.join(m['lab'].split('/')[:2]) }"
        rows.append(
            f"<tr><td>{m['number']:02d}</td>"
            f"<td><a href=\"{lesson}\">{m['title']}</a></td>"
            f"<td>{m['core_question']}</td>"
            f"<td class=\"num\">{m['effort_hours']} h</td>"
            f"<td><a href=\"{lab_link}\">{m['lab'].split('/')[-1].replace('lab-', 'Lab ')}</a></td></tr>"
        )
    return "\n".join(rows)


def build_index() -> None:
    body = f"""
<h1>Harness Engineering</h1>
<p>A free, open-source course on building the runtime around an AI model —
the part that makes an agent's work <em>reliable</em> instead of occasionally brilliant.
The formula the course is built on: <strong>agent = model + harness</strong>.</p>

<h2>What is here</h2>
<table>
<tr><td><a href="roadmap.html">Roadmap</a></td><td>15 modules in four levels, each with a lesson, quiz and lab</td></tr>
<tr><td><a href="labs.html">Labs</a></td><td>16 hands-on labs — build it, then break it on purpose</td></tr>
<tr><td><a href="experiments.html">Experiments</a></td><td>same model, different harness — the measured difference</td></tr>
<tr><td><a href="interviews.html">Interviews</a></td><td>150 questions, 25 coding challenges, 10 mock sessions</td></tr>
<tr><td><a href="flashcards.html">Flashcards</a></td><td>200 cards for spaced repetition</td></tr>
<tr><td><a href="simulator.html">Simulator</a></td><td>step through an agent loop and watch it fail honestly</td></tr>
</table>

<h2>How to start</h2>
<ol>
<li>Read <a href="{REPO}/chapters/module-01/lesson.md">Module 01 — fundamentals</a> (~4 h).</li>
<li>Clone and run the reference runtime offline — no API key, no cost:
<pre><code>git clone https://github.com/AdilShamim8/Harness-Engineering.git
cd Harness-Engineering
python -m harness.cli demo
pip install -e ".[dev]"
pytest</code></pre></li>
<li>Build the loop yourself in <a href="{REPO_TREE}/labs/lab-01-minimal-agent-loop">Lab 01</a>, including the required break step.</li>
</ol>
<p>If you come from backend, ML or FDE work there are
<a href="{REPO_TREE}/paths">role-based paths</a>; the vocabulary you need is in
<a href="{REPO}/GLOSSARY.md">the glossary</a>.</p>

<h2>Who it is for</h2>
<p>Engineers who will build or evaluate agent infrastructure: the loops, tool contracts,
permissions, checkpoints, evaluation — everything except the model weights.
Basic Python reading skill is enough to start; nothing needs a GPU or a paid API.
"""
    (WEB / "index.html").write_text(layout("index.html", "Home", body), encoding="utf-8")


def build_roadmap(curriculum: dict) -> None:
    total_hours = sum(m["effort_hours"] for m in curriculum["modules"])
    body = f"""
<h1>Roadmap</h1>
<p>{len(curriculum['modules'])} modules in four levels, about {total_hours} hours with labs.
Each module has a lesson, a runnable example, a quiz and interview prep.
Or follow a <a href="{REPO_TREE}/paths">role path</a> / schedule instead.</p>

<h2>Level 1 — foundations</h2>
<table>
<tr><th>#</th><th>Module</th><th>Core question</th><th>Effort</th><th>Lab</th></tr>
{module_rows_level(curriculum, 1)}
</table>

<h2>Level 2 — core engineering</h2>
<table>
<tr><th>#</th><th>Module</th><th>Core question</th><th>Effort</th><th>Lab</th></tr>
{module_rows_level(curriculum, 2)}
</table>

<h2>Level 3 — production engineering</h2>
<table>
<tr><th>#</th><th>Module</th><th>Core question</th><th>Effort</th><th>Lab</th></tr>
{module_rows_level(curriculum, 3)}
</table>

<h2>Level 4 — advanced engineering</h2>
<table>
<tr><th>#</th><th>Module</th><th>Core question</th><th>Effort</th><th>Lab</th></tr>
{module_rows_level(curriculum, 4)}
</table>
"""
    (WEB / "roadmap.html").write_text(layout("roadmap.html", "Roadmap", body), encoding="utf-8")


def module_rows_level(curriculum: dict, level: int) -> str:
    rows = []
    for m in curriculum["modules"]:
        if m["level"] != level:
            continue
        lesson = f"{REPO}/chapters/{m['directory']}/lesson.md"
        lab_dir = "/".join(m["lab"].split("/")[:2])
        rows.append(
            f"<tr><td>{m['number']:02d}</td>"
            f"<td><a href=\"{lesson}\">{m['title']}</a></td>"
            f"<td>{m['core_question']}</td>"
            f"<td class=\"num\">{m['effort_hours']} h</td>"
            f"<td><a href=\"{REPO_TREE}/{lab_dir}\">{m['lab'].split('/')[-1].replace('lab-', 'Lab ')}</a></td></tr>"
        )
    return "\n".join(rows)


def build_labs() -> None:
    body = f"""
<h1>Labs</h1>
<p>Sixteen progressive labs. Each states the problem, the setup and the tasks,
then requires a <em>break step</em>: you make your own build fail on purpose,
so you know which guard catches it. Solutions and tests are included — attempt first.</p>
<p>All run offline: <code>pytest labs/lab-01-minimal-agent-loop</code> for any lab.</p>

<h2>Level 1</h2>
<ul>
<li><a href="{REPO_TREE}/labs/lab-01-minimal-agent-loop">Lab 01 — the minimal agent loop</a>: build the loop, then break it (module 01)</li>
<li><a href="{REPO_TREE}/labs/lab-02-typed-tools">Lab 02 — typed tools</a>: turn a stringly-typed tool into typed tools (module 04)</li>
<li><a href="{REPO_TREE}/labs/lab-03-tool-permissions">Lab 03 — tool permissions</a>: deny by default, allow by rule (module 08)</li>
</ul>

<h2>Level 2</h2>
<ul>
<li><a href="{REPO_TREE}/labs/lab-04-context-compaction">Lab 04 — context compaction</a>: keep the action ledger when summarizing (module 03)</li>
<li><a href="{REPO_TREE}/labs/lab-05-persistent-state">Lab 05 — persistent state</a>: crash the process and resume cleanly (module 05)</li>
<li><a href="{REPO_TREE}/labs/lab-06-safe-file-editing">Lab 06 — safe file editing</a>: path rules and atomic writes (module 06)</li>
<li><a href="{REPO_TREE}/labs/lab-07-retry-timeout-recovery">Lab 07 — retry and timeouts</a>: idempotency-aware retry policy (module 07)</li>
<li><a href="{REPO_TREE}/labs/lab-08-tracing">Lab 08 — tracing</a>: structured events and what they reveal (module 10)</li>
</ul>

<h2>Level 3</h2>
<ul>
<li><a href="{REPO_TREE}/labs/lab-09-verification">Lab 09 — verification</a>: artifact criteria catch the liar (module 09)</li>
<li><a href="{REPO_TREE}/labs/lab-10-session-handoff">Lab 10 — session handoff</a>: a new session continues the work (module 05)</li>
<li><a href="{REPO_TREE}/labs/lab-11-concurrent-tools">Lab 11 — concurrent tools</a>: parallel calls, real races (module 11)</li>
<li><a href="{REPO_TREE}/labs/lab-12-model-routing-cost">Lab 12 — routing and cost</a>: prove a router saves money (module 12)</li>
<li><a href="{REPO_TREE}/labs/lab-13-prompt-injection-defense">Lab 13 — prompt injection defense</a>: layer the defenses (module 08)</li>
<li><a href="{REPO_TREE}/labs/lab-14-multi-agent-coordination">Lab 14 — multi-agent coordination</a>: ownership and epochs (module 11)</li>
</ul>

<h2>Level 4</h2>
<ul>
<li><a href="{REPO_TREE}/labs/lab-15-event-replay">Lab 15 — event replay</a>: diff two runs, build a regression guard (module 10)</li>
<li><a href="{REPO_TREE}/labs/lab-16-regression-eval">Lab 16 — regression evaluation</a>: the before/after table (module 09)</li>
</ul>
"""
    (WEB / "labs.html").write_text(layout("labs.html", "Labs", body), encoding="utf-8")


def build_experiments() -> None:
    """Experiment table is derived from experiments/results/summary.json —
    the file the runner writes — never typed by hand (counts that drift are
    the audit's D15-class defect)."""
    summary = json.loads((ROOT / "experiments" / "results" / "summary.json")
                         .read_text(encoding="utf-8"))
    rows = []
    for variant in summary["variants"]:
        name = variant["config"]
        label = name.split("-", 1)[1] if "-" in name else name
        rate = variant["success_rate"]
        rate_text = f"{rate * 100:.1f}%" if rate is not None else "undefined"
        reliable = variant.get("reliability")
        reliable_text = f"{reliable * 100:.1f}%" if reliable is not None else "undefined"
        rows.append(
            f"<tr><td>{name} — {label}</td><td class=\"num\">{variant['runs']}</td>"
            f"<td class=\"num\">{variant['successes']}</td><td class=\"num\">{rate_text}</td>"
            f"<td class=\"num\">{reliable_text}</td></tr>"
        )
    trials = summary["trials"]
    task_count = summary["task_count"]
    reported = sum(variant.get("agent_reported_completions", 0) for variant in summary["variants"])
    body = f"""
<h1>Experiments</h1>
<h2>Same model, different harness</h2>
<p>Five harness configurations run identical scripted tasks ({task_count} task shapes
× {trials} trials each), and every configuration is scored by the <em>same external
evaluator</em> against the same acceptance criteria — so the comparison is fair.
What differs is each harness's own outcome record: the minimal loop (A) stops at
“agent-reported completion” when the scripted liar claims success, while verified
harnesses record a failed verification. The claim/verification gap — not the
scoreboard — is the trap.</p>
<table>
<tr><th>Config</th><th>Runs</th><th>Pass</th><th>Verified rate</th><th>Reliability</th></tr>
{chr(10).join(rows)}
</table>
<p>Agent-reported completions across all configs: {reported} — recorded separately,
never counted as success.</p>
<p>Labels, honestly: offline, deterministic mock model, synthetic tasks — a method
demonstration, not a frontier-model benchmark. The hosted-model extension is
documented as NOT RUN, with reproduction commands.
Full report and raw per-trial data: <a href="{REPO}/experiments/report.md">experiments/report.md</a>.</p>

<h2>Architecture case studies</h2>
<p>Ten open-source agent systems read through a harness lens (metadata observed 2026-12):
Codex, Claude Code, OpenHands, Gemini CLI, Goose, Aider, SWE-agent, Pydantic AI,
LangGraph, OpenAI Agents SDK. What everyone ships (typed tools, instruction files,
git audit) and where they genuinely differ:
<a href="{REPO}/case-studies/README.md">case studies</a>.</p>
"""
    (WEB / "experiments.html").write_text(layout("experiments.html", "Experiments", body), encoding="utf-8")


def build_interviews() -> None:
    body = f"""
<h1>Interview prep</h1>
<p>Everything is provenance-labeled: nothing is claimed to be a real company question.</p>
<table>
<tr><td><a href="{REPO}/interviews/question-bank.md">Question bank</a></td><td>150 questions, 15 categories, with answer keys</td></tr>
<tr><td><a href="{REPO}/interviews/coding-challenges.md">Coding challenges</a></td><td>25 runnable problems — <code>pytest interviews/test_challenges.py</code></td></tr>
<tr><td><a href="{REPO}/interviews/system-design-cases.md">System design</a></td><td>15 cases with answer skeletons</td></tr>
<tr><td><a href="{REPO}/interviews/take-homes.md">Take-homes</a></td><td>10 time-boxed assignments with rubrics</td></tr>
<tr><td><a href="{REPO}/interviews/mock-interviews.md">Mock interviews</a></td><td>10 complete sessions, junior to senior</td></tr>
</table>
<p>The drill is the five-part answer: requirement → options → decision and why → cost →
what would flip the decision. Practice it out loud; the mock sessions are the loop.</p>
"""
    (WEB / "interviews.html").write_text(layout("interviews.html", "Interviews", body), encoding="utf-8")


def build_flashcards() -> None:
    body = """
<h1>Flashcards</h1>
<p>200 cards in four decks, one per course level. Space flips, arrows navigate;
progress is kept in your browser only. Data ships with the site.</p>
<div class="flash">
  <p>
    <select id="deck-select" aria-label="Deck">
      <option value="level-1-foundations">Level 1 — foundations</option>
      <option value="level-2-core">Level 2 — core engineering</option>
      <option value="level-3-production">Level 3 — production</option>
      <option value="level-4-advanced">Level 4 — advanced</option>
    </select>
    <span id="deck-progress"></span>
  </p>
  <button id="flash-card" class="flash-card" type="button"><span id="flash-front"></span></button>
  <p>
    <button id="flash-prev" type="button">← Prev</button>
    <button id="flash-flip" type="button">Flip (space)</button>
    <button id="flash-next" type="button">Next →</button>
  </p>
</div>
"""
    (WEB / "flashcards.html").write_text(
        layout("flashcards.html", "Flashcards", body, '<script src="js/flashcards.js" defer></script>'),
        encoding="utf-8")


def build_simulator() -> None:
    body = """
<h1>Agent loop simulator</h1>
<p>A deterministic, hand-written model of the Module 02 loop — no model calls, no network,
nothing executes your input. Step through the turns and watch context, tool calls and
budgets interact.</p>
<p>
  <button id="sim-step" type="button">Step</button>
  <button id="sim-run" type="button">Run to end</button>
  <button id="sim-reset" type="button">Reset</button>
  <span id="sim-status"></span>
</p>
<ol id="sim-trace"></ol>
<p>What you should notice: the failing call repeats (loop pathology), the duplicate guard
breaks the loop, and the final answer is refused by verification because the artifact
never existed. All three are harness decisions.
<a href="REPO/chapters/module-02/lesson.md">Read Module 02</a>.</p>
""".replace("REPO/", f"{REPO}/")
    (WEB / "simulator.html").write_text(
        layout("simulator.html", "Simulator", body, '<script src="js/simulator.js" defer></script>'),
        encoding="utf-8")


def build_assets() -> None:
    """Hand-written assets live in scripts/website-src/ (the generator wipes
    website/ on every run, so nothing hand-written may live inside it)."""
    src = ROOT / "scripts" / "website-src"
    (WEB / "css").mkdir(parents=True, exist_ok=True)
    (WEB / "js").mkdir(parents=True, exist_ok=True)
    (WEB / "data").mkdir(parents=True, exist_ok=True)
    shutil.copy(src / "style.css", WEB / "css" / "style.css")
    shutil.copy(src / "flashcards.js", WEB / "js" / "flashcards.js")
    shutil.copy(src / "simulator.js", WEB / "js" / "simulator.js")
    for deck in sorted((ROOT / "flashcards").glob("*.json")):
        shutil.copy(deck, WEB / "data" / deck.name)


def main() -> None:
    if WEB.exists():
        shutil.rmtree(WEB)
    WEB.mkdir()
    curriculum = load_curriculum()
    build_index()
    build_roadmap(curriculum)
    build_labs()
    build_experiments()
    build_interviews()
    build_flashcards()
    build_simulator()
    build_assets()
    files = sorted(str(p.relative_to(WEB)) for p in WEB.rglob("*") if p.is_file())
    print(f"website: {len(files)} files")
    for path in files:
        print(f"  {path}")


if __name__ == "__main__":
    main()
