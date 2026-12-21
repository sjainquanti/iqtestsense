"""Generate sample HTML/PDF/Word reports for all hackathon experiments."""
from __future__ import annotations

import shutil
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
HACKATHON_OUT = ROOT / "hackathon" / "sample-reports"
TEST_IDS = ("EXP-001", "EXP-002", "EXP-003", "EXP-004")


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

    # Keep hackathon submission pack in sync
    hack_dir = HACKATHON_OUT / test_id
    hack_dir.mkdir(parents=True, exist_ok=True)
    for name in ("report.html", "report.pdf", "report.docx"):
        src = out_dir / name
        if src.exists():
            shutil.copy2(src, hack_dir / name)

    print(
        f"{test_id}: name={ingested.brief.test_name!r} "
        f"recommendation={analysis.recommendation} pdf={pdf} docx={docx}"
    )


if __name__ == "__main__":
    for tid in TEST_IDS:
        run(tid)
