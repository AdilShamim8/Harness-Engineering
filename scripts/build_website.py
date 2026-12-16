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
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from markdown_render import render_markdown  # noqa: E402

WEB = ROOT / "website"
REPO = "https://github.com/AdilShamim8/Harness-Engineering/blob/main"
REPO_TREE = "https://github.com/AdilShamim8/Harness-Engineering/tree/main"


def load_curriculum() -> dict:
    return json.loads((ROOT / "data" / "curriculum.json").read_text(encoding="utf-8"))


NAV_GROUPS = [
    ("Learn", [
        ("start.html", "Start Here"),
        ("handbook.html", "Handbook"),
        ("roadmap.html", "Roadmap"),
        ("paths.html", "Paths"),
        ("progress.html", "Progress"),
    ]),
    ("Build", [
        ("labs.html", "Labs"),
        ("experiments.html", "Experiments"),
        ("simulator.html", "Simulators"),
        ("debug.html", "Debug"),
        ("traces.html", "Traces"),
        ("skills.html", "Skills"),
        ("workflow.html", "Workflow"),
        ("slo.html", "SLO"),
    ]),
    ("Research", [
        ("research.html", "Research"),
        ("datasets.html", "Datasets"),
    ]),
    ("Interview", [
        ("interviews.html", "Interviews"),
        ("study.html", "Study"),
        ("flashcards.html", "Flashcards"),
    ]),
]


def layout(active: str, title: str, body: str, extra_head: str = "", assets: str = "") -> str:
    groups = " ".join(
        '<div class="nav-group"><p class="nav-group-label">{}</p><p class="nav-group-links">{}</p></div>'.format(
            group_label,
            " ".join(
                '<a href="{}{}"{}>{}</a>'.format(assets, href,
                                                ' aria-current="page"' if href == active else "",
                                                link_label)
                for href, link_label in links
            ),
        )
        for group_label, links in NAV_GROUPS
    )
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} — Harness Engineering</title>
<link rel="stylesheet" href="{assets}css/style.css">
{extra_head}
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header>
  <p class="site"><a href="{assets}index.html">Harness Engineering</a></p>
  <nav aria-label="Site sections"><div class="nav-groups">{groups}</div>
  <p class="nav-search"><button class="search-trigger" type="button" data-search-open>Search ⌘K</button></p></nav>
</header>
<main id="main">
{body}
</main>
<footer>
  <p><a href="https://github.com/AdilShamim8/Harness-Engineering">Source on GitHub</a> · MIT license · runs offline, no tracking.</p>
</footer>
<script src="{assets}js/search.js" defer></script>
</body>
</html>"""


def module_rows(curriculum: dict) -> str:
    rows = []
    for m in curriculum["modules"]:
        # m["directory"] is already "chapters/module-XX" — never prefix chapters/ again
        lesson = f"{REPO}/{m['directory']}/lesson.md"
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
    registry = json.loads((ROOT / "data" / "registry.json").read_text(encoding="utf-8"))
    counts = registry["counts"]
    total_hours = sum(
        m["effort_hours"] for m in json.loads((ROOT / "data" / "curriculum.json")
                                              .read_text(encoding="utf-8"))["modules"]
    )
    body = f"""
<h1>Beyond the model.</h1>
<p class="hero">Learn to engineer the systems that make AI agents reliable,
one component at a time.</p>
<p><a class="primary" href="start.html">Start learning</a> ·
<a href="roadmap.html">Explore the handbook</a></p>
<p class="muted">Free, open source, runs offline — no API key, no cost.
{counts['modules']} modules · {counts['labs']} labs · {counts['capstones']} capstones ·
{counts['interview_questions']} interview questions · about {total_hours} hours.</p>

<h2>Why this exists</h2>
<p>A strong model is not a reliable agent. An agent is a model plus a
harness — the loop, tools, context, state, permissions and verification
around it — and reliability is engineered <em>there</em>, or not at all.
This course teaches you to build that harness from first principles:
build it, break it on purpose, verify it, measure it.</p>

<h2>Try it: is the agent's word enough?</h2>
<p>An agent is asked to create a file. It claims completion. Toggle
independent verification and watch the same run get a different outcome —
because the file never existed.</p>
<div class="experiment">
  <p class="ask" id="vx-ask">
    <label><input type="checkbox" id="vx-toggle"> verify artifacts independently</label>
    <button id="vx-run" type="button">Run the task</button>
    <strong id="vx-outcome" class="vx-pass" aria-live="polite"></strong>
  </p>
  <ul id="vx-events" aria-label="run events"></ul>
  <p class="muted">The completion message was never evidence. This is the
  first idea of the course — and the reason every claim in it is
  verified against artifacts.</p>
</div>

<h2>The learning journey</h2>
<ol class="journey">
  <li>Understand the fundamentals — model, agent, harness, and why 90% per step compounds into failure.</li>
  <li>Build your first agent loop — turns, budgets, termination.</li>
  <li>Add tools and context — typed calls, schemas, budgets, compaction.</li>
  <li>Introduce persistent state — checkpoints, event sourcing, session handoffs.</li>
  <li>Add permissions and execution controls — deny by default, scoped approval, isolation.</li>
  <li>Add verification and recovery — artifact criteria, retry, unknown outcomes.</li>
  <li>Operate and observe the harness — traces, replay, token accounting.</li>
  <li>Evaluate and improve it — reliability, cost per success, controlled ablations.</li>
  <li>Complete production-oriented projects — the capstones.</li>
</ol>

<h2>Entry points</h2>
<table>
<tr><td><a href="start.html">Start Here</a></td><td>new to agents — the 30-second first step, no prerequisites</td></tr>
<tr><td><a href="roadmap.html">Roadmap</a></td><td>the {counts['modules']} modules in four levels, each with lesson, quiz and lab</td></tr>
<tr><td><a href="labs.html">Labs</a></td><td>{counts['labs']} hands-on labs — build it, then break it on purpose</td></tr>
<tr><td><a href="experiments.html">Experiments</a></td><td>same model, different harness — the measured difference</td></tr>
<tr><td><a href="interviews.html">Interviews</a></td><td>{counts['interview_questions']} questions, {counts['coding_challenges']} coding challenges, {counts['mock_interviews']} mock sessions</td></tr>
<tr><td><a href="flashcards.html">Flashcards</a></td><td>{counts['flashcards']} cards for spaced repetition</td></tr>
<tr><td><a href="simulator.html">Simulators</a></td><td>step the loop, the context budget, permissions and recovery</td></tr>
<tr><td><a href="debug.html">Debug playground</a></td><td>nine failure scenarios to diagnose, with progressive hints</td></tr>
<tr><td><a href="traces.html">Trace explorer</a></td><td>inspect a structured execution log with durations</td></tr>
<tr><td><a href="research.html">Research</a></td><td>the verified evidence registry behind every claim</td></tr>
<tr><td><a href="datasets.html">Datasets</a></td><td>benchmark cards with acquisition, schema and limitations</td></tr>
<tr><td><a href="study.html">Study mode</a></td><td>practice the interview bank with filters and hidden answers</td></tr>
<tr><td><a href="progress.html">Progress</a></td><td>your lesson completion, exportable and resettable</td></tr>
</table>
<p>If you come from backend, ML or FDE work there are
<a href="{REPO_TREE}/paths">role-based paths</a>; the vocabulary you need is in
<a href="{REPO}/GLOSSARY.md">the glossary</a>.</p>

<h2>Who it is for</h2>
<p>Engineers who will build or evaluate agent infrastructure: the loops, tool contracts,
permissions, checkpoints, evaluation — everything except the model weights.
Basic Python reading skill is enough to start; nothing needs a GPU or a paid API.
"""
    (WEB / "index.html").write_text(
        layout("index.html", "Home", body, '<script src="js/verify.js" defer></script>'),
        encoding="utf-8")


def lesson_link_rewriter(module_dir: str):
    """Rewrite a lesson's relative links for the website.

    The handbook slice renders lessons/ only — module directories (quiz.md,
    examples/) are NOT mirrored on the site, so every relative link must be
    resolved against the GitHub source, or the route dies:

    * same-directory links (README.md, quiz.md, examples/x.py) → GitHub
      file view of {module_dir}/<target>;
    * links climbing out of the module (../../research/…) → GitHub file
      view at the repo root;
    * a single ../ climb → GitHub directory view;
    * external http(s) links and anchors pass through unchanged.
    """
    def rewrite(target: str) -> str:
        if target.startswith(("http://", "https://", "#", "mailto:")) or "://" in target:
            return target
        if target.startswith("../../"):
            # a lesson lives in chapters/module-XX/; ../../ reaches the repo
            # root — link the GitHub file view (e.g. research/SOURCES.md)
            rest = target.replace("../../", "", 1)
            return f"{REPO}/{rest}"
        if target.startswith("../"):
            # a single climb (chapters/module-XX/../ …) → directory view
            rest = target.replace("../", "", 1)
            return f"{REPO_TREE}/{rest}"
        # same-directory link (README.md, quiz.md, examples/timeouts.py):
        # the file lives in the module directory on GitHub, not on the site
        return f"{REPO}/{module_dir}/{target}"

    return rewrite


def build_start() -> None:
    body = f"""
<h1>Start Here</h1>
<p class="hero">New to agents? This page gets you from zero to your first
verified harness decision in a few minutes — no prerequisites, no
installation, no API key.</p>

<h2>Four ideas, in plain language</h2>
<dl class="start-terms">
<dt>What is an AI model?</dt>
<dd>A model is a function: text in, text out. It has no memory between calls,
no hands, and no way to check its own work. Everything it "knows" about your
task must be in the text you send it.</dd>
<dt>What is an AI agent?</dt>
<dd>An agent is a model put in a loop: it calls a model, reads the response,
takes actions (through tools), and repeats until the task is done. The loop
is what turns a one-shot answerer into a doer — and what introduces every
failure mode this course teaches.</dd>
<dt>What is a harness?</dt>
<dd>The harness is everything around the model: the loop, the tools and their
contracts, the context it sees, the state it keeps, the permissions that gate
its actions, the verification that checks its claims. The agent = model +
harness formula: you buy the model; you <em>engineer</em> the harness.</dd>
<dt>Why is tool calling alone not enough?</dt>
<dd>A model with tools can act, but nothing checks that the actions worked,
that they were allowed, that state survived a crash, or that the final claim
is true. Those guarantees come from the harness — not from the model, and
never from the model's own confidence.</dd>
</dl>

<h2>Your first 30 seconds</h2>
<p>The homepage experiment is the whole course in miniature: an agent claims
a file exists; toggling independent verification changes the outcome.
<a href="index.html#try-it">Do it now</a> if you skipped it.</p>

<h2>Your first offline exercise</h2>
<p>Run the reference harness — deterministically, offline, no key:</p>
<pre><code>git clone https://github.com/AdilShamim8/Harness-Engineering.git
cd Harness-Engineering
python -m harness.cli demo</code></pre>
<p>Then <a href="lessons/module-01.html">read Module 01</a> (~4 h) in the
handbook and <a href="{REPO_TREE}/labs/lab-01-minimal-agent-loop">build the
loop yourself in Lab 01</a>, including the required break step: you make
your own build fail on purpose, so you know which guard catches it.</p>

<h2>Quick prerequisite check</h2>
<p>You are ready if you can read simple Python (a <code>for</code> loop, a
<code>dict</code>, a function call) and you know what a file path is. You do
<em>not</em> need: machine learning theory, GPU access, a paid API key, MCP,
orchestration frameworks, or distributed systems. Terms like those are
introduced in the course only when they become relevant, with definitions in
<a href="{REPO}/GLOSSARY.md">the glossary</a>.</p>

<h2>Pick your pathway</h2>
<table>
<tr><td><a href="roadmap.html">Complete beginner</a></td><td>Modules 01→15 in order; every term defined on first use</td></tr>
<tr><td><a href="{REPO}/paths/backend-engineer.md">Python / backend engineer</a></td><td>you know processes and files; skip to what agents add</td></tr>
<tr><td><a href="{REPO}/paths/aiml-engineer.md">AI/ML engineer</a></td><td>you know models; learn the runtime around them</td></tr>
<tr><td><a href="{REPO}/paths/forward-deployed-engineer.md">Forward-deployed engineer</a></td><td>reliability, permissions and verification first</td></tr>
<tr><td><a href="{REPO_TREE}/interviews">Interview candidate</a></td><td>question bank, challenges, mocks — all provenance-labeled</td></tr>
</table>
<p class="muted">Researcher, infra or other roles: the
<a href="{REPO_TREE}/paths">paths directory</a> lists every route.</p>
"""
    (WEB / "start.html").write_text(layout("start.html", "Start Here", body), encoding="utf-8")


def build_handbook(curriculum: dict) -> None:
    """The handbook hub: every module, rendered on the site."""
    registry = json.loads((ROOT / "data" / "registry.json").read_text(encoding="utf-8"))
    counts = registry["counts"]
    modules = curriculum["modules"]
    rows = []
    for m in modules:
        rows.append(
            f'<tr><td>{m["number"]:02d}</td>'
            f'<td><a href="lessons/module-{m["number"]:02d}.html">{m["title"]}</a></td>'
            f"<td>{m['core_question']}</td>"
            f'<td class="num">{m["effort_hours"]} h</td></tr>'
        )
    body = f"""
<h1>Handbook</h1>
<p>Every lesson of the course, rendered here — read on the site, no GitHub
required. {counts['lessons']} lessons across four levels; each has its
table of contents, previous/next navigation, estimated effort and a
mark-as-complete control (kept in your browser only).</p>
<table>
<tr><th>#</th><th>Lesson</th><th>Core question</th><th>Effort</th></tr>
{chr(10).join(rows)}
</table>
<p class="muted">Quizzes, runnable examples and interview prep stay beside the
lesson in the repository — every lesson page links to its source.</p>
"""
    (WEB / "handbook.html").write_text(layout("handbook.html", "Handbook", body), encoding="utf-8")


def build_paths() -> None:
    """Learning paths page, derived from the paths directory contents."""
    paths_dir = ROOT / "paths"
    role_paths = sorted(
        p for p in paths_dir.glob("*.md")
        if p.stem not in ("README", "30-day-schedule", "60-day-schedule", "90-day-schedule")
    )
    rows = []
    for path_file in role_paths:
        name = path_file.stem.replace("-", " ").title()
        first = path_file.read_text(encoding="utf-8").strip().splitlines()
        summary = next(
            (line.strip().lstrip("#").strip() for line in first[1:3] if line.strip()),
            f"{name} pathway",
        )
        rows.append(
            f'<tr><td><a href="{REPO}/paths/{path_file.name}">{name}</a></td>'
            f"<td>{summary[:120]}</td></tr>"
        )
    schedules = sorted(p.name for p in paths_dir.glob("*day-schedule.md"))
    schedule_links = ", ".join(
        f'<a href="{REPO}/paths/{name}">{name.replace("-schedule.md", "")}</a>' for name in schedules
    )
    body = f"""
<h1>Learning paths</h1>
<p>Role-based routes through the same 15 modules — skip what your background
already covers. Every path is a Markdown file in the repository.</p>
<table>
<tr><th>Path</th><th>Focus</th></tr>
{chr(10).join(rows)}
</table>
<h2>Time-boxed schedules</h2>
<p>{schedule_links} — the same material paced by calendar.</p>
"""
    (WEB / "paths.html").write_text(layout("paths.html", "Paths", body), encoding="utf-8")


def build_progress() -> None:
    """Personal progress hub: what is marked complete, export/import/reset."""
    body = """
<h1>Progress</h1>
<p>Lesson completion is recorded in this browser's local storage — no
account, no network, nothing leaves the machine. Export creates a file you
can import on another device; reset removes everything.</p>
<p id="progress-count" aria-live="polite"></p>
<ul id="progress-list"></ul>
<h2>Manage</h2>
<p>
<button id="progress-export" type="button">Export progress</button>
<button id="progress-import" type="button">Import progress</button>
<input type="file" id="progress-file" accept="application/json" hidden>
<button id="progress-reset" type="button" class="danger">Reset all</button>
</p>
<p id="progress-note" class="muted" aria-live="polite"></p>
<script src="js/progress_hub.js" defer></script>
"""
    (WEB / "progress.html").write_text(layout("progress.html", "Progress", body), encoding="utf-8")


# Small inline-SVG concept diagrams — one visual motif per harness concept,
# reused across lessons. Field-manual style: hairline strokes, currentColor,
# no fills beyond the accent. Rendered inline so they scale and follow the
# theme with the page.
_LESSON_SVGS = {
    "model": (
        '<svg class="lesson-figure" viewBox="0 0 320 96" role="img" '
        'aria-label="Diagram: the model is a function from context to tokens">'
        '<rect x="8" y="30" width="120" height="36" rx="4" fill="none" stroke="currentColor"/>'
        '<text x="68" y="52" text-anchor="middle" font-size="12">context</text>'
        '<path d="M128 48 h40 l8 0" stroke="currentColor" fill="none"/>'
        '<path d="M168 44 l10 4 -10 4" fill="currentColor"/>'
        '<circle cx="216" cy="48" r="30" fill="none" stroke="currentColor" stroke-width="2"/>'
        '<text x="216" y="52" text-anchor="middle" font-size="11">model</text>'
        '<path d="M246 48 h40" stroke="currentColor" fill="none"/>'
        '<path d="M278 44 l10 4 -10 4" fill="currentColor"/>'
        '<text x="292" y="52" font-size="12">tokens</text>'
        '</svg>'),
    "loop": (
        '<svg class="lesson-figure" viewBox="0 0 320 130" role="img" '
        'aria-label="Diagram: the agent loop turns model output into tool calls and observations">'
        '<path d="M20 30 h280 v70 h-280 z" fill="none" stroke="currentColor" stroke-dasharray="4 4"/>'
        '<text x="160" y="24" text-anchor="middle" font-size="12">agent loop</text>'
        '<circle cx="70" cy="65" r="22" fill="none" stroke="currentColor"/>'
        '<text x="70" y="69" text-anchor="middle" font-size="10">model</text>'
        '<rect x="140" y="50" width="90" height="30" rx="4" fill="none" stroke="currentColor"/>'
        '<text x="185" y="69" text-anchor="middle" font-size="10">tools / state</text>'
        '<path d="M92 58 h42" stroke="currentColor" fill="none" marker-end="url(#ar)"/>'
        '<path d="M232 72 h-90" stroke="currentColor" fill="none"/>'
        '<path d="M144 76 l-10 4 6 -8" fill="currentColor"/>'
        '<text x="160" y="120" text-anchor="middle" font-size="10">observation feeds the next turn</text>'
        '</svg>'),
    "budget": (
        '<svg class="lesson-figure" viewBox="0 0 320 96" role="img" '
        'aria-label="Diagram: the context window is a fixed budget competed for by four regions">'
        '<rect x="8" y="20" width="304" height="56" fill="none" stroke="currentColor"/>'
        '<rect x="8" y="20" width="80" height="56" fill="currentColor" fill-opacity="0.15"/>'
        '<text x="48" y="52" text-anchor="middle" font-size="10">instructions</text>'
        '<rect x="88" y="20" width="70" height="56" fill="currentColor" fill-opacity="0.08"/>'
        '<text x="123" y="52" text-anchor="middle" font-size="10">history</text>'
        '<rect x="158" y="20" width="70" height="56" fill="currentColor" fill-opacity="0.06"/>'
        '<text x="193" y="52" text-anchor="middle" font-size="10">retrieved</text>'
        '<rect x="228" y="20" width="84" height="56" fill="currentColor" fill-opacity="0.04"/>'
        '<text x="270" y="52" text-anchor="middle" font-size="10">tool output</text>'
        '<text x="160" y="14" text-anchor="middle" font-size="11">the window is a fixed budget</text>'
        '</svg>'),
    "gate": (
        '<svg class="lesson-figure" viewBox="0 0 320 96" role="img" '
        'aria-label="Diagram: every tool call passes a permission gate before it executes">'
        '<rect x="8" y="34" width="90" height="28" fill="none" stroke="currentColor"/>'
        '<text x="53" y="52" text-anchor="middle" font-size="10">model proposes</text>'
        '<path d="M98 48 h50" stroke="currentColor" fill="none"/>'
        '<path d="M148 48 l0 -14 h20 v28 h-20 z" fill="none" stroke="currentColor" stroke-width="2"/>'
        '<text x="158" y="20" text-anchor="middle" font-size="10">policy gate</text>'
        '<text x="158" y="86" text-anchor="middle" font-size="9">allow · ask · deny</text>'
        '<path d="M178 48 h50" stroke="currentColor" fill="none"/>'
        '<rect x="228" y="34" width="84" height="28" fill="none" stroke="currentColor"/>'
        '<text x="270" y="52" text-anchor="middle" font-size="10">execution</text>'
        '</svg>'),
}


def lesson_figure_svg(module_number: int) -> str:
    """One of four motifs per the module's thematic group — the diagrams
    teach the same lesson the prose does (model, loop, budget, gate)."""
    motifs = ["model", "loop", "budget", "gate"]
    return _LESSON_SVGS[motifs[(module_number - 1) % len(motifs)]]


def build_lessons(curriculum: dict) -> None:
    """One page per lesson: TOC, breadcrumbs, prev/next, source link,
    mark-as-complete. Content renders from chapters/*/lesson.md via the
    escaping renderer — readable without JavaScript (the progress button
    is the only piece that needs it)."""
    lessons_dir = WEB / "lessons"
    lessons_dir.mkdir(parents=True, exist_ok=True)
    modules = curriculum["modules"]
    lessons_root = WEB / "lessons"
    for position, m in enumerate(modules):
        # m["directory"] is already "chapters/module-XX" — never prefix it again
        source = ROOT / m["directory"] / "lesson.md"
        text = source.read_text(encoding="utf-8")
        # the lesson source opens with "# Lesson — <title>"; the page header
        # already renders that title as the one true <h1>, so drop the
        # duplicated markdown heading instead of rendering two h1s
        text = re.sub(r"^#\s*Lesson\s*[—-]\s*" + re.escape(m["title"]) + r"\s*\n", "", text)
        rendered = render_markdown(text, rewrite_link=lesson_link_rewriter(m["directory"]))
        prev_module = modules[position - 1] if position > 0 else None
        next_module = modules[position + 1] if position + 1 < len(modules) else None
        toc = "".join(
            f'<li><a href="#{h["id"]}">{h["text"]}</a></li>' for h in rendered.toc
        )
        prev_html = (f'<a class="lesson-nav-prev" href="module-{prev_module["number"]:02d}.html">'
                     f"← {prev_module['number']:02d} {prev_module['title']}</a>") if prev_module else ""
        next_html = (f'<a class="lesson-nav-next" href="module-{next_module["number"]:02d}.html">'
                     f"{next_module['number']:02d} {next_module['title']} →</a>") if next_module else ""
        # the next-lesson discovery block: title + the core question it answers
        next_discovery = (
            f'<aside class="next-lesson" aria-label="Next lesson">'
            f'<p class="next-lesson-label">Next lesson</p>'
            f'<p class="next-lesson-title"><a href="module-{next_module["number"]:02d}.html">'
            f"{next_module['number']:02d} — {next_module['title']}</a></p>"
            f"<p class=\"next-lesson-question\">{next_module['core_question']}</p>"
            f"</aside>") if next_module else (
            '<aside class="next-lesson" aria-label="Course complete">'
            '<p class="next-lesson-label">You reached the last lesson</p>'
            '<p class="next-lesson-title"><a href="../interviews.html">Interview preparation</a> '
            "and the capstones are the natural next steps.</p></aside>")
        lesson_url = f"{REPO}/{m['directory']}/lesson.md"  # directory already starts with chapters/
        body = f"""
<nav class="breadcrumbs" aria-label="Breadcrumb">
  <a href="../handbook.html">Handbook</a> / Module {m['number']:02d}
</nav>
<article class="lesson" data-module="{m['number']:02d}">
<header class="lesson-header">
  <p class="lesson-meta">Module {m['number']:02d} · Level {m['level']} ·
  {m['effort_hours']} h · <a href="{lesson_url}">source</a></p>
  <h1>{m['title']}</h1>
  <p class="lesson-question">{m['core_question']}</p>
  {lesson_figure_svg(m['number'])}
</header>
<nav class="toc" aria-label="Lesson contents">
  <h2>Contents</h2>
  <ul>{toc}</ul>
</nav>
{rendered.html}
<nav class="lesson-nav" aria-label="Lesson navigation">
  {prev_html}
  {next_html}
</nav>
<button class="lesson-complete primary" type="button"
        data-module="{m['number']:02d}" data-title="{m['title']}">
  Mark as complete
</button>
<p class="lesson-complete-state muted" data-state="{m['number']:02d}"></p>
{next_discovery}
</article>
<script src="../js/progress.js" defer></script>
"""
        page = layout(f"lessons/module-{m['number']:02d}.html", m["title"], body,
                      assets="../")
        (lessons_root / f"module-{m['number']:02d}.html").write_text(page, encoding="utf-8")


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
        # website-native lesson page — stays inside the site instead of bouncing to GitHub
        lesson = f"lessons/module-{m['number']:02d}.html"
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
<p>Nineteen progressive labs. Each states the problem, the setup and the tasks,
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
<li><a href="{REPO_TREE}/labs/lab-17-agent-skills">Lab 17 — reusable agent skills</a>: registry, progressive disclosure, trust gate, poisoned skill (module 04)</li>
<li><a href="{REPO_TREE}/labs/lab-18-workflow-state-machine">Lab 18 — workflow state machine</a>: transition table, crash-resume equivalence (module 07)</li>
<li><a href="{REPO_TREE}/labs/lab-19-slo-error-budget">Lab 19 — SLOs and error budgets</a>: compute the budget from real run records (module 10)</li>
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
<tr><td><a href="{REPO}/interviews/question-bank.md">Question bank</a></td><td>166 questions, 15 categories, with answer keys</td></tr>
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
flip then rate your recall — the scheduling is a documented SM-2-lite
spaced-repetition algorithm, and everything is kept in your browser only.</p>
<div class="flash">
  <p>
    <select id="deck-select" aria-label="Deck">
      <option value="level-1-foundations">Level 1 — foundations</option>
      <option value="level-2-core">Level 2 — core engineering</option>
      <option value="level-3-production">Level 3 — production</option>
      <option value="level-4-advanced">Level 4 — advanced</option>
    </select>
    <span id="deck-progress"></span>
    <span id="flash-due" class="muted"></span>
  </p>
  <button id="flash-card" class="flash-card" type="button"><span id="flash-front"></span></button>
  <p>
    <button id="flash-prev" type="button">← Prev</button>
    <button id="flash-flip" type="button">Flip (space)</button>
    <button id="flash-next" type="button">Next →</button>
  </p>
  <p id="flash-ratings" hidden>
    Rate your recall (keys 1–4):
    <button type="button" data-rating="0" class="srs-again">1 · Again</button>
    <button type="button" data-rating="1" class="srs-hard">2 · Hard</button>
    <button type="button" data-rating="2" class="srs-good">3 · Good</button>
    <button type="button" data-rating="3" class="srs-easy">4 · Easy</button>
  </p>
</div>
<p class="muted">Scheduling (SM-2-lite): Again resets the interval to now;
Hard multiplies the interval by 1.2; Good by the card's ease (starts 2.5);
Easy by ease×1.3. Ease is clamped to [1.3, 3.0], intervals to [0, 365]
days. Ratings, ease, intervals and next review dates are stored per card in
this browser only.</p>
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

<h2>More simulators</h2>
<ul>
  <li><a href="context-budget.html">Context budget</a> — how instructions, history, retrieval and tool output compete for a window (Module 03)</li>
  <li><a href="permissions.html">Tool permissions</a> — allow / deny / approval-required decisions on harmless simulated tools (Module 08)</li>
  <li><a href="recovery.html">Checkpoint and recovery</a> — interrupt, restore and resume without repeating side effects (Module 05)</li>
  <li><a href="skills.html">Skill registry</a> — discovery, load-on-demand and the trust gate, poison included (Module 04)</li>
  <li><a href="workflow.html">Workflow state machine</a> — legal transitions only, checkpoint, crash, resume (Module 07)</li>
  <li><a href="slo.html">SLO calculator</a> — the error budget over the real 45-run window (Module 10)</li>
  <li><a href="debug.html">Debugging playground</a> — nine failure scenarios to diagnose with progressive hints</li>
  <li><a href="traces.html">Trace explorer</a> — a structured execution log with durations and filters</li>
</ul>
""".replace("REPO/", f"{REPO}/")
    (WEB / "simulator.html").write_text(
        layout("simulator.html", "Simulator", body, '<script src="js/simulator.js" defer></script>'),
        encoding="utf-8")


def build_context_budget() -> None:
    body = """
<h1>Context budget simulator</h1>
<p>The model sees a fixed window every turn. Instructions, conversation history,
retrieved documents and tool output all compete for that space. Grow each region
until the budget breaks, then compact and watch the oldest history get dropped —
instructions never move.</p>
<div class="sim" id="ctx-sim">
  <p>
    <button type="button" data-grow="ctx-instructions">+10 instructions</button>
    <button type="button" data-grow="ctx-history">+10 history</button>
    <button type="button" data-grow="ctx-retrieved">+10 retrieved docs</button>
    <button type="button" data-grow="ctx-tools">+10 tool output</button>
    <button id="ctx-compact" type="button">Compact</button>
    <button id="ctx-reset" type="button">Reset</button>
  </p>
  <p>Budget used: <span id="ctx-used">110 / 100</span></p>
  <div class="ctx-bars" aria-hidden="true">
    <div class="ctx-bar ctx-instructions" id="ctx-instructions">instructions</div>
    <div class="ctx-bar ctx-history" id="ctx-history">history</div>
    <div class="ctx-bar ctx-retrieved" id="ctx-retrieved">retrieved</div>
    <div class="ctx-bar ctx-tools" id="ctx-tools">tool output</div>
  </div>
  <p id="ctx-note" aria-live="polite"></p>
  <p id="ctx-compactions" class="muted"></p>
</div>
<p>This is the Module 03 mechanics made visible: a budget is a policy decision,
compaction is a data-loss decision, and “just add more context” is a cost decision.
<a href="REPO/chapters/module-03/lesson.md">Read Module 03</a>.</p>
""".replace("REPO/", f"{REPO}/")
    (WEB / "context-budget.html").write_text(
        layout("context-budget.html", "Context budget", body,
               '<script src="js/simulators.js" defer></script>'),
        encoding="utf-8")


def build_permissions() -> None:
    body = """
<h1>Tool permission simulator</h1>
<p>Every tool call the model proposes passes a policy gate: allow, deny, or
approval-required. The defaults are deny — a tool with no rule is refused
outright, and a destructive tool stops for a human. Simulated tools only;
nothing here touches a filesystem.</p>
<div class="sim" id="perm-sim">
  <p>
    <button id="perm-try-unlisted" type="button">Try an unlisted tool</button>
    <button id="perm-reset" type="button">Reset</button>
  </p>
  <ol id="perm-trace"></ol>
  <p id="perm-note" aria-live="polite"></p>
</div>
<p>The pattern from Module 08: deny by default, allow by rule, ask for the
destructive tail. An approval is not a bypass — an unanswered ask is a denial.
<a href="REPO/chapters/module-08/lesson.md">Read Module 08</a>.</p>
""".replace("REPO/", f"{REPO}/")
    (WEB / "permissions.html").write_text(
        layout("permissions.html", "Tool permissions", body,
               '<script src="js/simulators.js" defer></script>'),
        encoding="utf-8")


def build_recovery() -> None:
    body = """
<h1>Checkpoint and recovery simulator</h1>
<p>Run the task, interrupt it mid-flight, then restore from the checkpoint and
resume. The side effect that already happened (a write) is recorded by
idempotency key and is not repeated — that is the whole difference between
“restart the task” and “resume the task”.</p>
<div class="sim" id="ckpt-sim">
  <p>
    <button id="ckpt-step" type="button">Step</button>
    <button id="ckpt-interrupt" type="button">Interrupt</button>
    <button id="ckpt-restore" type="button">Restore &amp; resume</button>
    <button id="ckpt-reset" type="button">Reset</button>
  </p>
  <p>Status: <span id="ckpt-status">idle</span></p>
  <ol id="ckpt-trace"></ol>
</div>
<p>What to watch: interrupting loses nothing that was checkpointed; resuming
does not re-run the completed write. Without the idempotency key the resumed
run would write report.md a second time — duplicate side effects are the
classic crash-recovery failure.
<a href="REPO/chapters/module-05/lesson.md">Read Module 05</a>.</p>
""".replace("REPO/", f"{REPO}/")
    (WEB / "recovery.html").write_text(
        layout("recovery.html", "Checkpoint and recovery", body,
               '<script src="js/simulators.js" defer></script>'),
        encoding="utf-8")


def build_skill_registry_sim() -> None:
    body = """
<h1>Skill registry simulator</h1>
<p>The model first sees only a ~50-token map (name + description per skill);
full SKILL.md text loads only when a skill is selected — progressive
disclosure applied to capabilities. The trust gate decides which tier the
loaded text enters: first-party becomes trusted instructions; third-party
arrives delimited as untrusted content — including the poisoned one.</p>
<div class="sim" id="skill-sim">
  <ul id="skill-list" class="skill-list"></ul>
  <p id="skill-map" class="muted"></p>
  <p id="skill-eager" class="muted"></p>
  <p id="skill-spent"></p>
  <p id="skill-note" aria-live="polite"></p>
  <p><button id="skill-reset" type="button">Reset</button></p>
</div>
<p>What to watch: the map cost stays flat per skill while the eager cost
grows with every skill's full size; loading the poisoned third-party skill
puts its instructions in the untrusted tier where they cannot take command
form — the permission gate would still deny the credentials column.
<a href="REPO/chapters/module-04/lesson.md">Read Module 04</a> ·
<a href="REPO/labs/lab-17-agent-skills">Lab 17</a>.</p>
""".replace("REPO/", f"{REPO}/")
    (WEB / "skills.html").write_text(
        layout("skills.html", "Skill registry", body,
               '<script src="js/skill-workflow-slo.js" defer></script>'),
        encoding="utf-8")


def build_workflow_sim() -> None:
    body = """
<h1>Workflow state machine simulator</h1>
<p>A workflow step as an explicit state machine: only legal transitions are
enabled — the rest are structurally impossible, not merely discouraged.
Checkpoint the position, crash the run, resume from the checkpoint, and
watch the machine refuse every illegal move.</p>
<div class="sim" id="wf-sim">
  <p>
    <span id="wf-state" class="wf-state wf-pending">pending</span>
    <span id="wf-crashes" class="muted"></span>
  </p>
  <p>
    <button type="button" data-event="start">start</button>
    <button type="button" data-event="succeed">succeed</button>
    <button type="button" data-event="fail">fail</button>
    <button type="button" data-event="cancel">cancel</button>
    <button type="button" data-event="retry">retry</button>
    <button type="button" data-event="resume">resume</button>
    <button type="button" data-event="block">block</button>
    <button type="button" data-event="unblock">unblock</button>
    <button id="wf-checkpoint" type="button">Checkpoint</button>
    <button id="wf-crash" type="button">Crash</button>
    <button id="wf-reset" type="button">Reset</button>
  </p>
  <p id="wf-note" aria-live="polite"></p>
  <ol id="wf-log"></ol>
</div>
<p>What to watch: after a crash, position comes back from the checkpoint —
not from flags — and the resumed run reaches the same terminal state the
un-crashed run would have. Disable a transition (remove failed→retry in
Lab 18's break step) and the step gets stuck loudly instead of silently.
<a href="REPO/chapters/module-07/lesson.md">Read Module 07</a> ·
<a href="REPO/labs/lab-18-workflow-state-machine">Lab 18</a>.</p>
""".replace("REPO/", f"{REPO}/")
    (WEB / "workflow.html").write_text(
        layout("workflow.html", "Workflow state machine", body,
               '<script src="js/skill-workflow-slo.js" defer></script>'),
        encoding="utf-8")


def build_slo_calculator() -> None:
    body = """
<h1>SLO and error-budget calculator</h1>
<p>Real executed data — the 45-run window of the Same Model, Different
Harness suite (30 verified successes; 15 failures, all the lazy-write
task's false claims; every run agent-reported). Move the target and watch
the error-budget verdict change: the budget is permission to be imperfect
on a schedule.</p>
<div class="sim" id="slo-sim">
  <p>
    <label for="slo-target">SLO target (verified success):</label>
    <input type="range" id="slo-target" min="50" max="100" value="66" step="1">
    <span id="slo-target-read"></span>
  </p>
  <p id="slo-rate"></p>
  <p id="slo-allowed"></p>
  <p id="slo-verdict" class="slo-verdict" aria-live="polite"></p>
  <p id="slo-note" class="muted"></p>
</div>
<p>What to watch: the break-even target for this window is 2/3 ≈ 66.7% —
30 of 45 runs succeed, 15 fail. At 66% the budget covers the known failure
class (within budget — ship); at 67% it is *already* exhausted (14.85
allowed < 15 actual — the floating-point lesson hiding in SLO arithmetic);
at 100% one failure exhausts it (an unusable objective is pager noise).
<a href="REPO/chapters/module-10/lesson.md">Read Module 10</a> ·
<a href="REPO/labs/lab-19-slo-error-budget">Lab 19</a>.</p>
""".replace("REPO/", f"{REPO}/")
    (WEB / "slo.html").write_text(
        layout("slo.html", "SLO calculator", body,
               '<script src="js/skill-workflow-slo.js" defer></script>'),
        encoding="utf-8")


def build_debug_playground() -> None:
    body = """
<h1>Debugging playground</h1>
<p>Nine controlled failure scenarios from (synthetic, clearly labeled) agent
runs. Read the trace, diagnose it from the choices, and use the hints
progressively — observation first, structure second, answer last. These are
the failure modes the whole course teaches you to prevent.</p>
<div class="sim" id="debug-playground">
  <p>
    <label for="debug-scenario">Scenario:</label>
    <select id="debug-scenario" aria-label="Choose a failure scenario"></select>
  </p>
  <h2 class="debug-h">Trace</h2>
  <ol id="debug-trace"></ol>
  <h2 class="debug-h">Your diagnosis</h2>
  <div id="debug-choices" role="radiogroup" aria-label="Diagnosis choices"></div>
  <p>
    <button id="debug-submit" type="button" class="primary">Submit diagnosis</button>
    <button id="debug-hint" type="button">Hint</button>
  </p>
  <p id="debug-verdict" aria-live="polite"></p>
  <p id="debug-hint" class="muted" aria-live="polite"></p>
</div>
<p class="muted">All traces are synthetic teaching artifacts in the shape of
real MiniHarness event logs — no real run data is present.</p>
<p>Systematic reading: what the run claimed, what the artifacts show, which
subsystem was missing. The same discipline as
<a href="REPO/chapters/module-09/lesson.md">Module 09</a>’s verification.</p>
""".replace("REPO/", f"{REPO}/")
    (WEB / "debug.html").write_text(
        layout("debug.html", "Debugging playground", body,
               '<script src="js/debugger.js" defer></script>'),
        encoding="utf-8")


def build_trace_explorer() -> None:
    body = """
<h1>Agent trace explorer</h1>
<p>A structured, sanitized execution log — the same event kinds MiniHarness
writes (task_start, model_call, tool_call, tool_result, state, verification,
run_end) with durations. Filter by event class; this is what observability
gives you that a chat transcript does not.</p>
<p class="muted">This trace is a synthetic example, clearly labeled — a
faithful shape of the real JSONL logs the reference harness writes.</p>
<div class="sim" id="trace-explorer">
  <p>
    <label for="trace-filter">Filter:</label>
    <select id="trace-filter" aria-label="Filter events by class">
      <option value="all">all events</option>
      <option value="model">model calls</option>
      <option value="tool">tool calls and results</option>
      <option value="system">system / state</option>
      <option value="ok">verification</option>
    </select>
    <span id="trace-count" class="muted"></span>
  </p>
  <ol id="trace-events"></ol>
</div>
<p>What a trace buys you in production: postmortems without guessing,
regression detection between harness versions, and the timing data that
guides where to spend your timeout budget.
<a href="REPO/chapters/module-10/lesson.md">Module 10</a>.</p>
""".replace("REPO/", f"{REPO}/")
    (WEB / "traces.html").write_text(
        layout("traces.html", "Trace explorer", body,
               '<script src="js/debugger.js" defer></script>'),
        encoding="utf-8")




def _research_rows() -> list:
    """Parse research/SOURCES.md mandatory table into display rows."""
    text = (ROOT / "research" / "SOURCES.md").read_text(encoding="utf-8")
    section = text.split("## Mandatory foundational sources", 1)[1]
    block = section.split("\n## ", 1)[0]
    rows = []
    for line in block.splitlines():
        if not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) < 4 or cells[0] in ("#", "---") or cells[0].startswith("---"):
            continue
        rows.append(cells)
    return rows


def build_research() -> None:
    rows = _research_rows()
    body_rows = []
    for cells in rows:
        number, source, retrieved, evidence, _notes = cells[0], cells[1], cells[2], cells[3], cells[4]
        link = re.search(r"\[([^\]]+)\]\(([^)]+)\)", source)
        label = link.group(1) if link else source
        url = link.group(2) if link else ""
        display = f'<a href="{url}">{label}</a>' if url else label
        body_rows.append(
            f"<tr><td class=\"num\">{number}</td><td>{display}</td>"
            f"<td>{retrieved}</td><td>{evidence}</td></tr>"
        )
    body = f"""
<h1>Research library</h1>
<p>The evidence registry behind every claim this course makes — sources are
listed only after being actually retrieved and verified by this project
(retrieval date recorded per source). Papers were verified via the arXiv
API, repositories via the GitHub REST API, articles by direct fetch.</p>
<table>
<tr><th>#</th><th>Source</th><th>Retrieved</th><th>Evidence type</th></tr>
{chr(10).join(body_rows)}
</table>
<p class="muted">Machine-readable snapshots live in <code>research/data/</code>
(JSONL/CSV, produced by <code>scripts/collectors/</code>); this page mirrors
the human-readable view in
<a href="{REPO}/research/SOURCES.md">research/SOURCES.md</a>.</p>
<p>Notes and limitations per source (licensing, caveats, observed star
counts) are in the repository file above; nothing here is presented as more
certain than its retrieval date.</p>
"""
    (WEB / "research.html").write_text(layout("research.html", "Research", body), encoding="utf-8")


def _dataset_field(text: str, label: str) -> str:
    """Extract a `- **Label:** value` field from a dataset card."""
    match = re.search(rf"^- \*\*{label}:\*\*\s*(.+)$", text, re.M)
    return match.group(1).strip() if match else ""


def build_datasets() -> None:
    """Dataset explorer: benchmark datasets and evaluation frameworks are
    derived from datasets/*.md cards but shown in separate sections — a
    framework is infrastructure you run, a dataset is tasks you measure on."""
    cards = sorted(p for p in (ROOT / "datasets").glob("*.md") if p.name != "README.md")
    dataset_rows = []
    framework_rows = []
    for card in cards:
        text = card.read_text(encoding="utf-8")
        name = card.stem.replace("-", " ").title()
        header = re.match(r"^# (.+)$", text, re.M).group(1)
        is_framework = "framework" in header.lower()
        what = _dataset_field(text, "What")
        source = _dataset_field(text, "Source")
        limitations = _dataset_field(text, "Limitations")
        url_match = re.search(r"https?://[^\s)]+", source)
        url = url_match.group(0).rstrip(".,;") if url_match else ""
        # source line: URL plus an "observed DATE: license, stars" note
        observed = re.search(r"\((observed[^)]+)\)", source)
        observed_note = observed.group(1) if observed else ""
        link = f'<a href="{url}">{url}</a>' if url else "— see the card"
        source_html = link + (f' <span class="muted">({observed_note})</span>' if observed_note else "")
        row = (f'<div class="dataset-card"><h2>{name}</h2>'
               f"<p><strong>What:</strong> {what}</p>"
               f"<p><strong>Source:</strong> {source_html}</p>"
               f"<p><strong>Limitations:</strong> {limitations}</p>"
               f'<p class="muted">Full card: <a href="{REPO}/datasets/{card.name}">{card.name}</a></p></div>')
        (framework_rows if is_framework else dataset_rows).append(row)
    body = f"""
<h1>Dataset explorer</h1>
<p>Benchmark datasets relevant to harness engineering, each with a verified
card covering acquisition, task schema, evaluation and limitations. Cards
exist only for sources we verified and could license-check; the wider
public landscape is listed as future work, not claimed.</p>

<h2>Benchmark datasets</h2>
<p>Task collections you measure an agent on — issue text, environment and a
grader that decides pass or fail.</p>
{chr(10).join(dataset_rows)}

<h2>Evaluation frameworks</h2>
<p>Infrastructure that runs the measurement: task environments, runners and
metrics. These are not datasets themselves — they host them.</p>
{chr(10).join(framework_rows)}

<p class="muted">A real-subset experiment on any of these datasets is
labeled NOT RUN where it has not been executed; reproduction commands are in
each card.</p>
"""
    (WEB / "datasets.html").write_text(layout("datasets.html", "Datasets", body), encoding="utf-8")
    print(f"datasets page: {len(dataset_rows)} datasets, {len(framework_rows)} frameworks")




def build_study_mode() -> None:
    """Interview study mode: the question bank rendered with filters,
    hidden answers, bookmarks and review-needed states. The bank itself is
    derived from interviews/question-bank.md — never typed by hand."""
    import html as html_escape

    text = (ROOT / "interviews" / "question-bank.md").read_text(encoding="utf-8")
    category = ""
    questions = []
    for line in text.splitlines():
        header = re.match(r"^## Category \d+ — (.+?) \(Module", line)
        if header:
            category = header.group(1)
            continue
        match = re.match(
            r"^(\d+)\. (.*?) \(([EMH]), (ORIG|DERIVED)\) — \*(.*)\*$", line)
        if match and category:
            questions.append({
                "id": int(match.group(1)),
                "question": html_escape.escape(match.group(2)),
                "difficulty": match.group(3),
                "provenance": match.group(4),
                "answer": html_escape.escape(match.group(5)),
                "category": category,
            })
    categories = sorted(set(q["category"] for q in questions))
    options = "".join(
        f'<option value="{html_escape.escape(cat)}">{html_escape.escape(cat)}</option>'
        for cat in categories)
    bank_json = json.dumps(questions, ensure_ascii=False)

    body = f"""
<h1>Interview study mode</h1>
<p>Practice the question bank with filters, hidden answers, bookmarks and
review-needed marks — all kept in your browser. Every item carries its
provenance label: original practice material or derived from public job
requirements. Nothing here is an authenticated company question.</p>
<div class="sim" id="study-mode">
  <p>
    <label for="study-category">Category:</label>
    <select id="study-category" aria-label="Filter by category">
      <option value="all">all categories</option>
      {options}
    </select>
    <label for="study-difficulty">Difficulty:</label>
    <select id="study-difficulty" aria-label="Filter by difficulty">
      <option value="all">all</option>
      <option value="E">easy</option>
      <option value="M">medium</option>
      <option value="H">hard</option>
    </select>
    <span id="study-count" class="muted"></span>
  </p>
  <ol id="study-list"></ol>
</div>
<p>The same bank powers the repository version:
<a href="{REPO}/interviews/question-bank.md">interviews/question-bank.md</a>.</p>
<script>window.INTERVIEW_BANK = {bank_json};</script>
"""
    (WEB / "study.html").write_text(
        layout("study.html", "Study mode", body, '<script src="js/study.js" defer></script>'),
        encoding="utf-8")
    print(f"study mode: {len(questions)} questions, {len(categories)} categories")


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
    shutil.copy(src / "simulators.js", WEB / "js" / "simulators.js")
    shutil.copy(src / "debugger.js", WEB / "js" / "debugger.js")
    shutil.copy(src / "study.js", WEB / "js" / "study.js")
    shutil.copy(src / "verify.js", WEB / "js" / "verify.js")
    shutil.copy(src / "progress.js", WEB / "js" / "progress.js")
    shutil.copy(src / "search.js", WEB / "js" / "search.js")
    shutil.copy(src / "progress_hub.js", WEB / "js" / "progress_hub.js")
    shutil.copy(src / "skill-workflow-slo.js", WEB / "js" / "skill-workflow-slo.js")
    for deck in sorted((ROOT / "flashcards").glob("*.json")):
        shutil.copy(deck, WEB / "data" / deck.name)


TAG_RE = re.compile(r"<[^>]+>")


def _page_text(html: str) -> str:
    """Visible text of a generated page (tags stripped, whitespace folded)."""
    text = TAG_RE.sub(" ", html)
    return re.sub(r"\s+", " ", text).strip()


def build_search_index() -> None:
    """The search index is derived from the generated pages themselves —
    never typed by hand, so it can never list a page that does not exist
    or miss one that does. Titles come from each page's <h1>.

    The index is embedded into every page as a JSON island before </body>
    (works over file:// and any static host, no fetch) and also written to
    website/search.json for reuse by other tools."""
    pages = []
    for path in sorted(WEB.rglob("*.html")):
        url = str(path.relative_to(WEB))
        html = path.read_text(encoding="utf-8")
        h1 = re.search(r"<h1[^>]*>(.*?)</h1>", html, re.S)
        title = TAG_RE.sub("", h1.group(1)).strip() if h1 else url
        kind = "lesson" if url.startswith("lessons/") else "page"
        pages.append({
            "url": url,
            "title": title,
            "kind": kind,
            "text": _page_text(html)[:4000],
        })
    payload = json.dumps({"pages": pages}, ensure_ascii=False)
    island = ('<script type="application/json" id="search-index">'
              + payload + "</script>")
    for page in pages:  # inject the island on every page, once
        path = WEB / page["url"]
        html = path.read_text(encoding="utf-8")
        html = html.replace("</body>", island + "\n</body>")
        path.write_text(html, encoding="utf-8")
    (WEB / "search.json").write_text(json.dumps({"pages": pages}, indent=1), encoding="utf-8")
    print(f"search index: {len(pages)} pages, island embedded on each")


def main() -> None:
    if WEB.exists():
        shutil.rmtree(WEB)
    WEB.mkdir()
    curriculum = load_curriculum()
    build_index()
    build_start()
    build_handbook(curriculum)
    build_lessons(curriculum)
    build_paths()
    build_progress()
    build_roadmap(curriculum)
    build_labs()
    build_experiments()
    build_interviews()
    build_flashcards()
    build_simulator()
    build_context_budget()
    build_permissions()
    build_recovery()
    build_skill_registry_sim()
    build_workflow_sim()
    build_slo_calculator()
    build_debug_playground()
    build_trace_explorer()
    build_research()
    build_datasets()
    build_study_mode()
    build_assets()
    build_search_index()
    files = sorted(str(p.relative_to(WEB)) for p in WEB.rglob("*") if p.is_file())
    print(f"website: {len(files)} files")
    for path in files:
        print(f"  {path}")


if __name__ == "__main__":
    main()
