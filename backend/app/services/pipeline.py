from __future__ import annotations

import json
import traceback
from pathlib import Path

from ..config import load_settings
from .charts import build_charts
from .ingest import ingest_upload
from .jobs import job_dir, update_job
from .narrative import generate_narrative
from .quality import assess_quality
from .report_docx import build_report_docx
from .report_html import analysis_payload, export_basename, render_report_html
from .report_pdf import html_to_pdf
from .stats import analyze


def process_job(job_id: str, filename: str, content: bytes, brief_text: str, test_id: str | None) -> None:
    try:
        update_job(job_id, status="ingesting")
        ingested = ingest_upload(filename, content, brief_text=brief_text, test_id=test_id)
        # persist upload
        dest = job_dir(job_id) / ("input" + Path(filename).suffix.lower())
        dest.write_bytes(content)
        (job_dir(job_id) / "brief.txt").write_text(brief_text or "", encoding="utf-8")

        update_job(job_id, status="analyzing", meta={"test_id": ingested.brief.test_id})
        quality = assess_quality(ingested.daily, ingested.brief, ingested.raw_variant_map)
        analysis = analyze(ingested.daily, ingested.brief, quality)
        chart_bundle = build_charts(analysis)

        update_job(job_id, status="writing")
        settings = load_settings()
        narrative = generate_narrative(ingested.brief, analysis, quality, settings)
        html = render_report_html(ingested.brief, analysis, quality, narrative, chart_bundle)
        html_path = job_dir(job_id) / "report.html"
        html_path.write_text(html, encoding="utf-8")

        payload = analysis_payload(ingested.brief, analysis, quality, narrative)
        (job_dir(job_id) / "analysis.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")

        try:
            pdf_bytes = html_to_pdf(html)
            (job_dir(job_id) / "report.pdf").write_bytes(pdf_bytes)
            pdf_ready = True
        except Exception as pdf_exc:
            pdf_ready = False
            (job_dir(job_id) / "pdf_error.txt").write_text(str(pdf_exc), encoding="utf-8")

        try:
            docx_bytes = build_report_docx(
                ingested.brief, analysis, quality, narrative, chart_bundle
            )
            (job_dir(job_id) / "report.docx").write_bytes(docx_bytes)
            docx_ready = True
        except Exception as docx_exc:
            docx_ready = False
            (job_dir(job_id) / "docx_error.txt").write_text(str(docx_exc), encoding="utf-8")

        basename = export_basename(ingested.brief)
        update_job(
            job_id,
            status="ready",
            meta={
                "test_id": ingested.brief.test_id,
                "test_name": ingested.brief.test_name,
                "export_basename": basename,
                "recommendation": analysis.recommendation,
                "winner": analysis.winner,
                "narrative_source": narrative.source,
                "pdf_ready": pdf_ready,
                "docx_ready": docx_ready,
                "available_tests": ingested.available_tests,
                "quality_critical": quality.critical_count,
                "quality_warnings": quality.warning_count,
            },
        )
    except Exception as exc:
        update_job(
            job_id,
            status="failed",
            error=str(exc),
            meta={"traceback": traceback.format_exc()},
        )
