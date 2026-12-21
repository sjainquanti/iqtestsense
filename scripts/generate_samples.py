"""Generate sample HTML/PDF reports for EXP-001 and EXP-004."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from backend.app.config import AppSettings
from backend.app.services.charts import build_charts
from backend.app.services.ingest import ingest_upload
from backend.app.services.narrative import generate_narrative
from backend.app.services.quality import assess_quality
from backend.app.services.report_docx import build_report_docx
from backend.app.services.report_html import render_report_html
from backend.app.services.report_pdf import html_to_pdf
from backend.app.services.stats import analyze

SAMPLE = ROOT / "samples" / "AI Hackathon 2026 Raw Test Data 1.xlsx"
OUT = ROOT / "samples" / "outputs"


def run(test_id: str) -> None:
    content = SAMPLE.read_bytes()
    ingested = ingest_upload(SAMPLE.name, content, test_id=test_id)
    quality = assess_quality(ingested.daily, ingested.brief, ingested.raw_variant_map)
    analysis = analyze(ingested.daily, ingested.brief, quality)
    chart_bundle = build_charts(analysis)
    narrative = generate_narrative(ingested.brief, analysis, quality, AppSettings())
    html = render_report_html(ingested.brief, analysis, quality, narrative, chart_bundle)
    out_dir = OUT / test_id
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "report.html").write_text(html, encoding="utf-8")
    try:
        (out_dir / "report.pdf").write_bytes(html_to_pdf(html))
        pdf = "ok"
    except Exception as exc:
        pdf = f"failed: {exc}"
    try:
        (out_dir / "report.docx").write_bytes(
            build_report_docx(ingested.brief, analysis, quality, narrative, chart_bundle)
        )
        docx = "ok"
    except Exception as exc:
        docx = f"failed: {exc}"
    print(f"{test_id}: recommendation={analysis.recommendation} pdf={pdf} docx={docx}")


if __name__ == "__main__":
    for tid in ("EXP-001", "EXP-004"):
        run(tid)
