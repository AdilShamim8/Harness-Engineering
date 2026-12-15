"""Tests for the handbook Markdown renderer (scripts/markdown_render.py).

The safety property under test: no raw HTML from a lesson ever reaches the
output — input is escaped before tags are constructed. Plus: the subset the
15 lessons actually use (headings, paragraphs, lists, quotes, tables, code
fences, inline markups) renders correctly, and links are rewritten through
the caller's policy.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from markdown_render import render_markdown  # noqa: E402


def test_raw_html_is_escaped_everywhere():
    evil = "<script>alert(1)</script> and <img src=x onerror=alert(2)>"
    out = render_markdown(evil).html
    assert "<script>" not in out and "<img" not in out
    assert "&lt;script&gt;" in out and "&lt;img" in out


def test_evil_inside_markup_constructs_is_escaped():
    out = render_markdown("**<b>bold</b>** and `<i>code</i>` and [x](<a>)").html
    assert "<b>bold</b>" not in out and "<i>" not in out
    assert "&lt;b&gt;bold" in out


def test_headings_get_ids_and_toc_collects_h2():
    out = render_markdown("# Title\n\n## 1. First\n\n### 1.1 Sub\n\n## 2. Second")
    assert out.headings[0]["text"] == "Title"
    assert [h["text"] for h in out.toc] == ["1. First", "2. Second"]
    assert '<h2 id="1-first">' in out.html
    assert '<h3 id="1-1-sub">' in out.html


def test_code_fence_escapes_and_labels_language():
    out = render_markdown("```python\nx = '<b>not html</b>'\n```").html
    assert "python" in out
    assert "&lt;b&gt;not html&lt;/b&gt;" in out
    assert "<pre><code>" in out


def test_mermaid_fence_renders_as_readable_source():
    out = render_markdown("```mermaid\nflowchart LR\n  A --> B\n```").html
    # rendered as an ordinary code block: readable without any JS or plugin
    assert "flowchart LR" in out and "<pre><code>" in out


def test_tables_render_with_wrapper():
    out = render_markdown("| A | B |\n| --- | --- |\n| 1 | 2 |").html
    assert '<div class="table-wrap"><table>' in out
    assert "<th>A</th>" in out and "<td>1</td>" in out


def test_lists_ordered_and_unordered():
    out = render_markdown("- one\n- two\n\n1. first\n2. second").html
    assert "<ul><li>one</li><li>two</li></ul>" in out
    assert "<ol><li>first</li><li>second</li></ol>" in out


def test_blockquote_joins_lines():
    out = render_markdown("> **Prediction:** a\n> b").html
    assert "<blockquote>" in out and "<strong>Prediction:</strong>" in out


def test_links_go_through_the_rewrite_policy():
    seen = []

    def rewrite(target):
        seen.append(target)
        return "REWRITTEN"

    out = render_markdown("[text](somewhere.md)", rewrite_link=rewrite)
    assert out.html == '<p><a href="REWRITTEN">text</a></p>'
    assert seen == ["somewhere.md"]


def test_all_fifteen_lessons_render_without_escaping_leaks():
    """Every real lesson must render with zero raw HTML tags in text
    positions — the sanitizer contract holds on the actual corpus."""
    chapters = Path(__file__).resolve().parents[1] / "chapters"
    lessons = sorted(chapters.glob("module-*/lesson.md"))
    assert len(lessons) == 15
    for lesson in lessons:
        out = render_markdown(lesson.read_text(encoding="utf-8")).html
        for banned in ("<script", "<img", "<iframe", "<object", "<embed", "onerror="):
            assert banned not in out, f"{banned} leaked from {lesson.name}"
        # and every heading id is a valid fragment
        for heading in render_markdown(lesson.read_text(encoding="utf-8")).headings:
            assert heading["id"].replace("-", "").isalnum() or not heading["id"]
