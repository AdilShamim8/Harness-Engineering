"""Quality gate: internal links, curriculum metadata consistency, placeholders."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MD_LINK = re.compile(r"\]\(([^)#]+?)(#[^)]*)?\)")
PLACEHOLDERS = re.compile(r"XXX|TODO|待补充|【[^】]*】")

def markdown_files():
    return list(ROOT.rglob("*.md"))

def test_all_relative_markdown_links_resolve():
    broken = []
    for path in markdown_files():
        if {"node_modules", ".git", "website"} & set(path.parts):
            continue
        for match in MD_LINK.finditer(path.read_text(encoding="utf-8")):
            target = match.group(1).strip()
            if target.startswith(("http://", "https://", "mailto:")):
                continue
            resolved = (path.parent / target).resolve()
            if not resolved.exists():
                broken.append(f"{path.relative_to(ROOT)} -> {target}")
    assert not broken, "broken internal links:\n" + "\n".join(broken[:20])

def test_curriculum_registry_matches_chapters():
    registry = json.loads((ROOT / "data/curriculum.json").read_text())
    registered = {m["id"] for m in registry["modules"]}
    on_disk = {d.name for d in (ROOT / "chapters").iterdir() if d.is_dir()}
    assert registered == on_disk, f"registry={registered ^ on_disk} mismatch"

def test_registered_modules_have_required_files():
    registry = json.loads((ROOT / "data/curriculum.json").read_text())
    missing = [f"{m['id']}/{f}" for m in registry["modules"]
               for f in ("lesson.md", "quiz.md", "README.md")
               if not (ROOT / m["directory"] / f).exists()]
    assert not missing, f"modules missing required files: {missing}"

def test_no_placeholder_text_in_content():
    offenders = []
    for path in (ROOT / "chapters").rglob("*.md"):
        for index, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if PLACEHOLDERS.search(line) and "PLACEHOLDERS" not in line:
                offenders.append(f"{path.relative_to(ROOT)}:{index}")
    assert not offenders, "placeholder text found:\n" + "\n".join(offenders[:10])
