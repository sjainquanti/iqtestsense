from __future__ import annotations

import base64
import io
import re
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.shared import Inches, Pt, RGBColor

from .charts import ChartBundle
from .ingest import Brief
from .narrative import Narrative
from .quality import QualityReport
from .stats import AnalysisResult

_NAVY = RGBColor(0x00, 0x1A, 0x4D)
_INK = RGBColor(0x2B, 0x2F, 0x38)
_MUTED = RGBColor(0x5C, 0x64, 0x70)
_ACCENT = RGBColor(0xF7, 0x7E, 0x08)
_BOLD_RE = re.compile(r"\*\*(.+?)\*\*")
_ASSETS_DIR = Path(__file__).resolve().parents[1] / "assets"


def _set_run_font(run, *, size: int = 11, bold: bool = False, color: RGBColor = _INK) -> None:
    run.bold = bold
    run.font.size = Pt(size)
    run.font.color.rgb = color
    run.font.name = "Calibri"
    r = run._element
    rPr = r.get_or_add_rPr()
    rFonts = rPr.get_or_add_rFonts()
    rFonts.set(qn("w:ascii"), "Calibri")
    rFonts.set(qn("w:hAnsi"), "Calibri")


def _add_runs_with_bold(paragraph, text: str, *, size: int = 11, color: RGBColor = _INK) -> None:
    parts = _BOLD_RE.split(text or "")
    for i, part in enumerate(parts):
        if not part:
            continue
        run = paragraph.add_run(part)
        _set_run_font(run, size=size, bold=(i % 2 == 1), color=color)


def _add_paragraph(
    doc: Document,
    text: str,
    *,
    size: int = 11,
    bold: bool = False,
    color: RGBColor = _INK,
    space_after: int = 8,
) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.space_before = Pt(0)
    if bold and "**" not in (text or ""):
        run = p.add_run(text or "")
        _set_run_font(run, size=size, bold=True, color=color)
    else:
        _add_runs_with_bold(p, text or "", size=size, color=color)


def _add_heading(doc: Document, text: str, level: int = 1) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(16 if level == 1 else 10)
    p.paragraph_format.space_after = Pt(8)
    run = p.add_run(text)
    _set_run_font(run, size=16 if level == 1 else 13, bold=True, color=_NAVY)


def _set_cell_shading(cell, hex_color: str) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), hex_color)
    shd.set(qn("w:val"), "clear")
    tcPr.append(shd)


def _fill_header_row(row, labels: list[str]) -> None:
    for cell, label in zip(row.cells, labels):
        cell.text = ""
        p = cell.paragraphs[0]
        run = p.add_run(label)
        _set_run_font(run, size=9, bold=True, color=_MUTED)
        _set_cell_shading(cell, "F3F6FC")


def _fill_row(row, values: list[str]) -> None:
    for cell, value in zip(row.cells, values):
        cell.text = ""
        p = cell.paragraphs[0]
        run = p.add_run(value)
        _set_run_font(run, size=10, color=_INK)


def _pct(x: float | None, digits: int = 2) -> str:
    if x is None:
        return "—"
    return f"{x * 100:.{digits}f}%"


def _money(x: float | None) -> str:
    if x is None:
        return "—"
    return f"${x:,.2f}"


def _add_chart(doc: Document, chart_b64: str | None, takeaway: str | None, width: float = 6.2) -> None:
    if not chart_b64:
        return
    stream = io.BytesIO(base64.b64decode(chart_b64))
    doc.add_picture(stream, width=Inches(width))
    last = doc.paragraphs[-1]
    last.alignment = WD_ALIGN_PARAGRAPH.CENTER
    last.paragraph_format.space_after = Pt(4)
    if takeaway:
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(12)
        label = p.add_run("Takeaway — ")
        _set_run_font(label, size=10, bold=True, color=_NAVY)
        body = p.add_run(takeaway)
        _set_run_font(body, size=10, color=_INK)


def _add_recommendation_box(doc: Document, analysis: AnalysisResult, narrative: Narrative) -> None:
    decision = analysis.recommendation.capitalize()
    if analysis.winner:
        decision = f"{decision} — ship {analysis.winner}"

    label = doc.add_paragraph()
    label.paragraph_format.space_before = Pt(6)
    label.paragraph_format.space_after = Pt(2)
    run = label.add_run("RECOMMENDED ACTION")
    _set_run_font(run, size=10, bold=True, color=_NAVY)

    title = doc.add_paragraph()
    title.paragraph_format.space_after = Pt(6)
    run = title.add_run(decision)
    _set_run_font(run, size=13, bold=True, color=_NAVY)

    for para in re.split(r"\n\s*\n", narrative.recommendations or ""):
        chunk = para.strip()
        if chunk:
            _add_paragraph(doc, chunk, size=11, color=_INK, space_after=8)


def build_report_docx(
    brief: Brief,
    analysis: AnalysisResult,
    quality: QualityReport,
    narrative: Narrative,
    charts: ChartBundle | dict[str, str],
) -> bytes:
    if isinstance(charts, ChartBundle):
        images = charts.images
        takeaways = charts.takeaways
    else:
        images = charts
        takeaways = {}

    doc = Document()
    section = doc.sections[0]
    section.top_margin = Inches(0.7)
    section.bottom_margin = Inches(0.7)
    section.left_margin = Inches(0.85)
    section.right_margin = Inches(0.85)

    # Header: product + iQuanti logo
    header = doc.add_paragraph()
    header.paragraph_format.space_after = Pt(4)
    brand = header.add_run("iQTestSense")
    _set_run_font(brand, size=10, bold=True, color=_ACCENT)

    logo_path = _ASSETS_DIR / "iquanti-logo.png"
    if logo_path.exists():
        logo_para = doc.add_paragraph()
        logo_para.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        logo_para.paragraph_format.space_before = Pt(0)
        logo_para.paragraph_format.space_after = Pt(8)
        run = logo_para.add_run()
        run.add_picture(str(logo_path), width=Inches(1.35))

    title = doc.add_paragraph()
    title.paragraph_format.space_after = Pt(8)
    run = title.add_run(brief.test_name or brief.test_id)
    _set_run_font(run, size=22, bold=True, color=_NAVY)

    _add_paragraph(doc, narrative.executive_summary, size=11, color=_MUTED, space_after=10)

    meta_bits = [
        f"Test ID: {brief.test_id}",
        f"Type: {brief.test_type or 'A/B or multivariate'}",
        f"Window: {brief.start_date or '—'} → {brief.end_date or '—'}",
        f"Confidence: {analysis.confidence_level * 100:.0f}%",
        f"Decision: {analysis.recommendation}",
    ]
    _add_paragraph(doc, "  |  ".join(meta_bits), size=9, color=_MUTED, space_after=12)

    _add_recommendation_box(doc, analysis, narrative)

    _add_heading(doc, "1. Experiment Overview")
    overview = [
        ("Objective", brief.objective or "Not provided."),
        ("Hypothesis", brief.hypothesis or "Not provided."),
        ("Audience", brief.audience or "Not provided."),
        (
            "Variants",
            brief.variants or ", ".join(m.variant for m in analysis.variant_metrics),
        ),
        ("Planned split", brief.planned_split or "Not provided."),
        ("Primary metric", analysis.primary_metric),
    ]
    if brief.secondary_metrics:
        overview.append(("Secondary metrics", brief.secondary_metrics))
    if brief.free_text:
        overview.append(("Analyst brief", brief.free_text))
    if brief.notes:
        overview.append(("Notes", brief.notes))
    for label, value in overview:
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(4)
        strong = p.add_run(f"{label}. ")
        _set_run_font(strong, size=11, bold=True, color=_INK)
        body = p.add_run(str(value))
        _set_run_font(body, size=11, color=_INK)

    _add_heading(doc, "2. Performance Summary")
    _add_chart(doc, images.get("conversion_rate"), takeaways.get("conversion_rate"))

    table = doc.add_table(rows=1, cols=9)
    table.style = "Table Grid"
    _fill_header_row(
        table.rows[0],
        [
            "Variant",
            "Visitors",
            "Conversions",
            "Conv. Rate",
            "ATC Rate",
            "Bounce Rate",
            "Revenue",
            "AOV",
            "Avg Session (s)",
        ],
    )
    for m in analysis.variant_metrics:
        row = table.add_row()
        _fill_row(
            row,
            [
                m.variant,
                f"{m.visitors:,}",
                f"{m.conversions:,}",
                _pct(m.conversion_rate),
                _pct(m.atc_rate),
                _pct(m.bounce_rate),
                _money(m.revenue_usd),
                _money(m.aov),
                f"{m.avg_session_seconds:.1f}" if m.avg_session_seconds is not None else "—",
            ],
        )
    doc.add_paragraph().paragraph_format.space_after = Pt(8)

    _add_chart(doc, images.get("sample_size"), takeaways.get("sample_size"))
    if images.get("device"):
        _add_heading(doc, "Device breakdown", level=2)
        _add_chart(doc, images.get("device"), takeaways.get("device"))

    _add_heading(doc, "3. Statistical Analysis")
    _add_chart(doc, images.get("lift"), takeaways.get("lift"))
    stats_table = doc.add_table(rows=1, cols=8)
    stats_table.style = "Table Grid"
    _fill_header_row(
        stats_table.rows[0],
        ["Variant", "Abs. Lift", "Rel. Lift", "z", "p-value", "CI low", "CI high", "Significant?"],
    )
    for c in analysis.comparisons:
        row = stats_table.add_row()
        _fill_row(
            row,
            [
                c.variant,
                f"{c.absolute_lift * 100:.2f} pp",
                f"{c.relative_lift * 100:.2f}%",
                f"{c.z_stat:.3f}",
                f"{c.p_value:.4f}",
                f"{c.ci_low * 100:.2f} pp",
                f"{c.ci_high * 100:.2f} pp",
                f"Yes ({c.direction})" if c.significant else "No",
            ],
        )
    _add_paragraph(
        doc,
        "Lift and significance are computed with a two-proportion z-test versus Control. "
        "Confidence intervals are for the absolute difference in conversion rates.",
        size=10,
        color=_MUTED,
        space_after=8,
    )

    _add_heading(doc, "4. Key Findings & Insights")
    for item in narrative.key_findings:
        p = doc.add_paragraph(style="List Bullet")
        p.paragraph_format.space_after = Pt(4)
        _add_runs_with_bold(p, item, size=11, color=_INK)

    _add_heading(doc, "5. Business Impact")
    for para in re.split(r"\n\s*\n", narrative.business_impact or ""):
        chunk = para.strip()
        if chunk:
            _add_paragraph(doc, chunk, size=11, space_after=8)

    _add_heading(doc, "6. Recommendations & Next Steps")
    _add_recommendation_box(doc, analysis, narrative)

    _add_heading(doc, "7. Data Quality & Limitations")
    for flag in quality.to_dicts():
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(6)
        sev = p.add_run(f"{str(flag.get('severity', '')).upper()} — ")
        _set_run_font(sev, size=10, bold=True, color=_INK)
        msg = p.add_run(str(flag.get("message", "")))
        _set_run_font(msg, size=10, color=_INK)

    footer = doc.add_paragraph()
    footer.paragraph_format.space_before = Pt(18)
    run = footer.add_run(
        f"Narrative source: {narrative.source}. "
        "Calculations are deterministic for the same input; prose may vary when an LLM is configured."
    )
    _set_run_font(run, size=9, color=_MUTED)

    out = io.BytesIO()
    doc.save(out)
    return out.getvalue()
