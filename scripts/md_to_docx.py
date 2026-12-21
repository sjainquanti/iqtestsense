"""Convert hackathon Markdown docs to Word (.docx) and remove the .md sources."""
from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
HACKATHON = ROOT / "hackathon"

NAVY = RGBColor(0x00, 0x1A, 0x4D)
INK = RGBColor(0x2B, 0x2F, 0x38)
MUTED = RGBColor(0x5C, 0x64, 0x70)
ACCENT = RGBColor(0xF7, 0x7E, 0x08)

FILES = [
    HACKATHON / "README.md",
    HACKATHON / "SETUP.md",
    HACKATHON / "ARCHITECTURE.md",
    HACKATHON / "SUMMARY.md",
    HACKATHON / "DEMO.md",
    HACKATHON / "sample-reports" / "README.md",
]


def _set_run(run, *, size=11, bold=False, italic=False, color=INK, name="Calibri") -> None:
    run.bold = bold
    run.italic = italic
    run.font.size = Pt(size)
    run.font.color.rgb = color
    run.font.name = name
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.get_or_add_rFonts()
    rFonts.set(qn("w:ascii"), name)
    rFonts.set(qn("w:hAnsi"), name)


def _shade_cell(cell, hex_color: str) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), hex_color)
    shd.set(qn("w:val"), "clear")
    tcPr.append(shd)


def _add_inline(paragraph, text: str, *, size=11, color=INK) -> None:
    # Rewrite .md links to .docx in prose
    text = text.replace(".md)", ".docx)").replace(".md`", ".docx`")
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"\1 (\2)", text)
    parts = re.split(r"(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)", text)
    for part in parts:
        if not part:
            continue
        if part.startswith("**") and part.endswith("**"):
            run = paragraph.add_run(part[2:-2])
            _set_run(run, size=size, bold=True, color=color)
        elif part.startswith("*") and part.endswith("*") and not part.startswith("**"):
            run = paragraph.add_run(part[1:-1])
            _set_run(run, size=size, italic=True, color=color)
        elif part.startswith("`") and part.endswith("`"):
            run = paragraph.add_run(part[1:-1])
            _set_run(run, size=size, color=MUTED, name="Consolas")
        else:
            run = paragraph.add_run(part)
            _set_run(run, size=size, color=color)


def _parse_table(lines: list[str]) -> list[list[str]]:
    rows = []
    for line in lines:
        if re.match(r"^\|?\s*:?-{3,}", line.replace("|", " | ")):
            # separator row like |---|---|
            if set(line.replace("|", "").replace(":", "").replace("-", "").strip()) <= set():
                continue
            # still skip pure separator
            cells = [c.strip() for c in line.strip("|").split("|")]
            if all(re.fullmatch(r":?-{3,}:?", c.replace(" ", "")) for c in cells if c):
                continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        rows.append(cells)
    # filter separator rows that slipped through
    cleaned = []
    for row in rows:
        if row and all(re.fullmatch(r":?-+:?", c.replace(" ", "")) for c in row):
            continue
        cleaned.append(row)
    return cleaned


def md_to_docx(md_path: Path, docx_path: Path) -> None:
    raw = md_path.read_text(encoding="utf-8")
    # Point internal doc references at Word files
    raw = raw.replace(".md)", ".docx)").replace(".md`", ".docx`").replace(".md ", ".docx ")
    raw = raw.replace("SETUP.md", "SETUP.docx").replace("ARCHITECTURE.md", "ARCHITECTURE.docx")
    raw = raw.replace("SUMMARY.md", "SUMMARY.docx").replace("DEMO.md", "DEMO.docx")
    raw = raw.replace("README.md", "README.docx")

    doc = Document()
    section = doc.sections[0]
    section.top_margin = Inches(0.75)
    section.bottom_margin = Inches(0.75)
    section.left_margin = Inches(0.9)
    section.right_margin = Inches(0.9)

    lines = raw.splitlines()
    i = 0
    in_code = False
    code_lines: list[str] = []

    while i < len(lines):
        line = lines[i]

        if line.strip().startswith("```"):
            if in_code:
                p = doc.add_paragraph()
                p.paragraph_format.space_after = Pt(10)
                run = p.add_run("\n".join(code_lines))
                _set_run(run, size=9, color=INK, name="Consolas")
                code_lines = []
                in_code = False
            else:
                in_code = True
            i += 1
            continue

        if in_code:
            code_lines.append(line)
            i += 1
            continue

        if not line.strip():
            i += 1
            continue

        # Tables
        if line.strip().startswith("|"):
            table_lines = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                table_lines.append(lines[i])
                i += 1
            rows = _parse_table(table_lines)
            if not rows:
                continue
            cols = max(len(r) for r in rows)
            table = doc.add_table(rows=len(rows), cols=cols)
            table.style = "Table Grid"
            for r_idx, row in enumerate(rows):
                for c_idx in range(cols):
                    cell = table.rows[r_idx].cells[c_idx]
                    cell.text = ""
                    p = cell.paragraphs[0]
                    val = row[c_idx] if c_idx < len(row) else ""
                    _add_inline(p, val, size=9 if r_idx else 9, color=MUTED if r_idx == 0 else INK)
                    if r_idx == 0:
                        for run in p.runs:
                            run.bold = True
                        _shade_cell(cell, "F3F6FC")
            doc.add_paragraph().paragraph_format.space_after = Pt(8)
            continue

        # Headings
        heading = re.match(r"^(#{1,3})\s+(.*)$", line)
        if heading:
            level = len(heading.group(1))
            text = heading.group(2).strip()
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(16 if level == 1 else 12)
            p.paragraph_format.space_after = Pt(8)
            run = p.add_run(text)
            size = {1: 20, 2: 14, 3: 12}[level]
            _set_run(run, size=size, bold=True, color=NAVY if level <= 2 else INK)
            if level == 1:
                brand = doc.add_paragraph()
                brand.paragraph_format.space_after = Pt(10)
                r = brand.add_run("iQTestSense  ·  iQuanti")
                _set_run(r, size=10, bold=True, color=ACCENT)
            i += 1
            continue

        # Bullets / numbered
        bullet = re.match(r"^[-*]\s+(.*)$", line)
        numbered = re.match(r"^(\d+)\.\s+(.*)$", line)
        checklist = re.match(r"^- \[[ xX]\]\s+(.*)$", line)
        if checklist:
            p = doc.add_paragraph(style="List Bullet")
            _add_inline(p, "☐ " + checklist.group(1), size=11)
            i += 1
            continue
        if bullet:
            p = doc.add_paragraph(style="List Bullet")
            _add_inline(p, bullet.group(1), size=11)
            i += 1
            continue
        if numbered:
            p = doc.add_paragraph(style="List Number")
            _add_inline(p, numbered.group(2), size=11)
            i += 1
            continue

        # Normal paragraph
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(8)
        _add_inline(p, line.strip(), size=11)
        i += 1

    docx_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(docx_path)
    print(f"wrote {docx_path.relative_to(ROOT)}")


def main() -> None:
    for md in FILES:
        if not md.exists():
            print(f"skip missing {md}")
            continue
        # sample-reports/README.md -> Sample-Reports-Overview.docx for clarity at folder root name
        if md.name == "README.md" and md.parent.name == "sample-reports":
            out = md.parent / "Sample-Reports-Overview.docx"
        elif md.name == "README.md":
            out = md.parent / "Submission-Pack-Index.docx"
        else:
            out = md.with_suffix(".docx")
        md_to_docx(md, out)
        md.unlink()
        print(f"removed {md.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
