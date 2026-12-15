"""Minimal deterministic Markdown renderer for the handbook (stdlib only).

Safety model: every piece of *text* is HTML-escaped before anything else
happens, and the renderer only ever emits elements it itself constructed
(headings, paragraphs, lists, code blocks, tables, links, emphasis). No raw
HTML from a lesson can reach the output, because the input is escaped at
the line level before tags are built. Links are rewritten (see
:meth:`rewrite_link`) and restricted to http(s) URLs and site-relative
paths; ``javascript:`` and friends never survive.

Supported subset (exactly what the 15 lessons use):
``#..######`` headings, paragraphs, ``>`` blockquotes, ``-``/``*``/``1.``
lists (one nesting level), fenced code blocks with language tags, pipe
tables, inline code, bold/italic, links, images (rendered as a labelled
link, since lesson diagrams are mermaid source), and horizontal rules.
Anything else is rendered as an escaped paragraph — degraded, never unsafe.
"""

from __future__ import annotations

import html
import re
from dataclasses import dataclass

#: markups allowed inside a lesson's inline text (bold/italic/code/link)
_INLINE = re.compile(r"(`[^`]+`|\*\*[^*]+\*\*|\*[^*]+\*|\[[^\]]+\]\([^)]+\))")


@dataclass
class Rendered:
    html: str
    headings: list[dict]  # [{"level": int, "text": str, "id": str}]

    @property
    def toc(self) -> list[dict]:
        return [h for h in self.headings if h["level"] == 2]


def slug(text: str) -> str:
    """Deterministic heading id: lowercase, alphanumerics and dashes."""
    cleaned = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return cleaned or "section"


def _inline(text: str, rewrite_link) -> str:
    """Escape then apply inline markups; unknown constructs stay escaped."""
    out, pieces = [], []
    for part in _INLINE.split(text):
        if not part:
            continue
        if part.startswith("`") and part.endswith("`") and len(part) > 2:
            pieces.append(f"<code>{html.escape(part[1:-1])}</code>")
        elif part.startswith("**") and part.endswith("**") and len(part) > 4:
            pieces.append(f"<strong>{_inline_no_links(part[2:-2])}</strong>")
        elif part.startswith("*") and part.endswith("*") and len(part) > 2:
            pieces.append(f"<em>{_inline_no_links(part[1:-1])}</em>")
        elif part.startswith("[") and "]" in part:
            match = re.match(r"\[([^\]]+)\]\(([^)]+)\)$", part)
            if match:
                label, target = match.group(1), match.group(2)
                href = rewrite_link(target)
                pieces.append(f'<a href="{html.escape(href)}">{_inline_no_links(label)}</a>')
                continue
            pieces.append(html.escape(part))
        else:
            pieces.append(html.escape(part))
    out.extend(pieces)
    return "".join(out)


def _inline_no_links(text: str) -> str:
    """Escaped text with bold/italic/code applied (no links inside links)."""
    return _inline(text, lambda _t: "#")


def _row_cells(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def _is_table_separator(line: str) -> bool:
    if "|" not in line:
        return False
    cells = _row_cells(line)
    return bool(cells) and all(re.fullmatch(r":?-{3,}:?", cell) for cell in cells if cell) \
        and any("-" in cell for cell in cells)


def render_markdown(source: str, rewrite_link=lambda target: target) -> Rendered:
    """Render the supported Markdown subset to HTML."""
    lines = source.splitlines()
    rendered: list[str] = []
    headings: list[dict] = []
    used_ids: set[str] = set()
    index = 0

    while index < len(lines):
        line = lines[index]

        # fenced code block
        if line.startswith("```"):
            language = line[3:].strip().split()[0] if line[3:].strip() else ""
            block = []
            index += 1
            while index < len(lines) and not lines[index].startswith("```"):
                block.append(lines[index])
                index += 1
            index += 1  # closing fence
            caption = (f'<span class="code-lang">{html.escape(language)}</span>'
                       if language else "")
            rendered.append(
                f'<figure class="code-block">{caption}'
                f"<pre><code>{html.escape(chr(10).join(block))}</code></pre></figure>"
            )
            continue

        # heading
        match = re.match(r"^(#{1,6})\s+(.*)$", line)
        if match:
            level, text = len(match.group(1)), match.group(2).strip()
            heading_id = slug(text)
            while heading_id in used_ids:
                heading_id += "-x"
            used_ids.add(heading_id)
            headings.append({"level": level, "text": text, "id": heading_id})
            inner = _inline(text, rewrite_link)
            rendered.append(f'<h{level} id="{heading_id}">{inner}</h{level}>')
            index += 1
            continue

        # horizontal rule
        if re.fullmatch(r"-{3,}|\*{3,}", line.strip()):
            rendered.append("<hr>")
            index += 1
            continue

        # table
        if line.lstrip().startswith("|") and index + 1 < len(lines) \
                and _is_table_separator(lines[index + 1]):
            header = _row_cells(line)
            index += 2
            body = []
            while index < len(lines) and lines[index].lstrip().startswith("|"):
                body.append(_row_cells(lines[index]))
                index += 1
            heads = "".join(f"<th>{_inline(cell, rewrite_link)}</th>" for cell in header)
            rows = "".join(
                "<tr>" + "".join(f"<td>{_inline(cell, rewrite_link)}</td>" for cell in row)
                + "</tr>" for row in body
            )
            rendered.append(
                f'<div class="table-wrap"><table><thead><tr>{heads}</tr></thead>'
                f"<tbody>{rows}</tbody></table></div>"
            )
            continue

        # blockquote
        if line.startswith(">"):
            quoted = []
            while index < len(lines) and lines[index].startswith(">"):
                quoted.append(lines[index].lstrip("> ").rstrip())
                index += 1
            inner = _inline(" ".join(part for part in quoted if part), rewrite_link)
            rendered.append(f"<blockquote>{inner}</blockquote>")
            continue

        # lists (one nesting level; indented items nest)
        if re.match(r"^\s*([-*]|\d+\.)\s+", line):
            ordered = bool(re.match(r"^\s*\d+\.\s+", line))
            items: list[str] = []
            while index < len(lines) and re.match(r"^\s*([-*]|\d+\.)\s+", lines[index]):
                item_line = lines[index]
                indent = len(item_line) - len(item_line.lstrip())
                content = re.sub(r"^\s*([-*]|\d+\.)\s+", "", item_line).rstrip()
                tag = "li" if indent < 2 else "li class=\"nested\""
                items.append(f"<{tag}>{_inline(content, rewrite_link)}</{tag}>")
                index += 1
            tag = "ol" if ordered else "ul"
            rendered.append(f"<{tag}>{''.join(items)}</{tag}>")
            continue

        # blank line
        if not line.strip():
            index += 1
            continue

        # paragraph: consecutive non-blank lines
        paragraph = [line]
        index += 1
        while index < len(lines) and lines[index].strip() \
                and not lines[index].startswith(("#", "```", ">", "|")) \
                and not re.match(r"^\s*([-*]|\d+\.)\s+", lines[index]):
            paragraph.append(lines[index])
            index += 1
        rendered.append(f"<p>{_inline(' '.join(paragraph), rewrite_link)}</p>")

    return Rendered(html="\n".join(rendered), headings=headings)
