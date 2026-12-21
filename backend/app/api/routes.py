from __future__ import annotations

import json
from pathlib import Path

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, HTMLResponse

from ..config import (
    SettingsUpdate,
    load_settings,
    public_settings,
    save_settings,
)
from ..services.charts import build_charts
from ..services.ingest import Brief, summarize_upload
from ..services.jobs import create_job, get_job, job_dir, run_in_background
from ..services.narrative import Narrative
from ..services.pipeline import process_job
from ..services.quality import QualityFlag, QualityReport
from ..services.report_docx import build_report_docx
from ..services.report_pdf import html_to_pdf
from ..services.stats import AnalysisResult, ComparisonResult, VariantMetrics

router = APIRouter(prefix="/api")

SAMPLE_WORKBOOK = (
    Path(__file__).resolve().parents[3]
    / "samples"
    / "AI Hackathon 2026 Raw Test Data 1.xlsx"
)


@router.get("/health")
def health() -> dict:
    return {"status": "ok"}


@router.get("/settings")
def get_settings() -> dict:
    return public_settings(load_settings()).model_dump()


@router.put("/settings")
def put_settings(body: SettingsUpdate) -> dict:
    current = load_settings()
    data = current.model_dump()
    updates = body.model_dump(exclude_unset=True)
    for key, value in updates.items():
        if value is None:
            continue
        if key == "api_key" and value.strip() == "":
            continue
        data[key] = value
    # Keep model aligned with provider defaults when model omitted
    if body.provider and not body.model:
        if body.provider == "openai":
            data["model"] = data.get("openai_model") or "gpt-4o-mini"
        else:
            data["model"] = data.get("anthropic_model") or "claude-3-5-haiku-latest"
    saved = save_settings(type(current)(**data))
    return public_settings(saved).model_dump()


@router.get("/demo/workbook")
def demo_workbook():
    if not SAMPLE_WORKBOOK.exists():
        raise HTTPException(404, "Sample workbook not found")
    return FileResponse(
        SAMPLE_WORKBOOK,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        filename="sample-test-data.xlsx",
    )


@router.post("/inspect")
async def inspect_upload(file: UploadFile = File(...)) -> dict:
    content = await file.read()
    if not content:
        raise HTTPException(400, "Empty file")
    try:
        summary = summarize_upload(file.filename or "upload.xlsx", content)
    except Exception as exc:
        raise HTTPException(400, f"Could not read file: {exc}") from exc
    # Keep legacy `tests` as id list for compatibility, plus rich `experiments`
    return {
        "filename": file.filename,
        "tests": [t["id"] for t in summary["tests"]],
        "experiments": summary["tests"],
    }


@router.post("/jobs")
async def start_job(
    file: UploadFile = File(...),
    brief: str = Form(""),
    test_id: str | None = Form(None),
) -> dict:
    content = await file.read()
    if not content:
        raise HTTPException(400, "Empty file")
    filename = file.filename or "upload.xlsx"
    lower = filename.lower()
    if not (lower.endswith(".xlsx") or lower.endswith(".xls") or lower.endswith(".csv")):
        raise HTTPException(400, "Only .xlsx, .xls, or .csv files are supported")

    job_id = create_job(filename, test_id=test_id)
    # write raw bytes into closure
    payload = content

    def _run() -> None:
        process_job(job_id, filename, payload, brief or "", test_id)

    run_in_background(_run)
    return {"id": job_id, "status": "queued"}


@router.get("/jobs/{job_id}")
def job_status(job_id: str) -> dict:
    job = get_job(job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    ready = job["status"] == "ready"
    return {
        "id": job["id"],
        "status": job["status"],
        "created_at": job["created_at"],
        "updated_at": job["updated_at"],
        "filename": job["filename"],
        "test_id": job["test_id"] or job["meta"].get("test_id"),
        "error": job["error"],
        "meta": job["meta"],
        "report_html_url": f"/api/jobs/{job_id}/report.html" if ready else None,
        "report_pdf_url": f"/api/jobs/{job_id}/report.pdf" if ready else None,
        "report_docx_url": f"/api/jobs/{job_id}/report.docx" if ready else None,
    }


def _export_filename(job: dict, extension: str) -> str:
    meta = job.get("meta") or {}
    stem = meta.get("export_basename")
    if not stem:
        name = meta.get("test_name") or meta.get("test_id") or job.get("test_id") or job["id"]
        safe = "".join(ch if ch.isalnum() or ch in "-_ " else "-" for ch in str(name)).strip()
        safe = "-".join(safe.split()) or f"report-{job['id']}"
        stem = safe[:80]
    return f"{stem}.{extension.lstrip('.')}"


def _rebuild_docx_from_analysis(job_id: str) -> bytes:
    analysis_path = job_dir(job_id) / "analysis.json"
    if not analysis_path.exists():
        raise HTTPException(404, "Report analysis missing")
    payload = json.loads(analysis_path.read_text(encoding="utf-8"))
    brief = Brief(**payload["brief"])
    analysis_data = payload["analysis"]
    analysis = AnalysisResult(
        variant_metrics=[VariantMetrics(**m) for m in analysis_data["variant_metrics"]],
        comparisons=[ComparisonResult(**c) for c in analysis_data["comparisons"]],
        device_breakdown=analysis_data.get("device_breakdown") or [],
        recommendation=analysis_data["recommendation"],
        recommendation_rationale=analysis_data["recommendation_rationale"],
        primary_metric=analysis_data["primary_metric"],
        winner=analysis_data.get("winner"),
        confidence_level=analysis_data["confidence_level"],
    )
    quality_flags = [QualityFlag(**f) for f in payload.get("quality") or []]
    quality = QualityReport(flags=quality_flags)
    narrative = Narrative(**payload["narrative"])
    charts = build_charts(analysis)
    return build_report_docx(brief, analysis, quality, narrative, charts)


@router.get("/jobs/{job_id}/report.html")
def report_html(job_id: str, download: bool = False) -> HTMLResponse:
    job = get_job(job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    if job["status"] != "ready":
        raise HTTPException(409, f"Report not ready (status={job['status']})")
    path = job_dir(job_id) / "report.html"
    if not path.exists():
        raise HTTPException(404, "Report HTML missing")
    headers = {}
    if download:
        headers["Content-Disposition"] = f'attachment; filename="{_export_filename(job, "html")}"'
    return HTMLResponse(path.read_text(encoding="utf-8"), headers=headers)


@router.get("/jobs/{job_id}/report.pdf")
def report_pdf(job_id: str):
    job = get_job(job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    if job["status"] != "ready":
        raise HTTPException(409, f"Report not ready (status={job['status']})")
    path = job_dir(job_id) / "report.pdf"
    if not path.exists():
        html_path = job_dir(job_id) / "report.html"
        if not html_path.exists():
            raise HTTPException(404, "Report missing")
        try:
            path.write_bytes(html_to_pdf(html_path.read_text(encoding="utf-8")))
        except Exception as exc:
            raise HTTPException(500, f"PDF generation failed: {exc}") from exc
    return FileResponse(
        path,
        media_type="application/pdf",
        filename=_export_filename(job, "pdf"),
    )


@router.get("/jobs/{job_id}/report.docx")
def report_docx(job_id: str):
    job = get_job(job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    if job["status"] != "ready":
        raise HTTPException(409, f"Report not ready (status={job['status']})")
    path = job_dir(job_id) / "report.docx"
    if not path.exists():
        try:
            path.write_bytes(_rebuild_docx_from_analysis(job_id))
        except HTTPException:
            raise
        except Exception as exc:
            raise HTTPException(500, f"Word export failed: {exc}") from exc
    return FileResponse(
        path,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        filename=_export_filename(job, "docx"),
    )
