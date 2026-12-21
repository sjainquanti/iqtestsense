# Architecture Overview — Test Reporting Agent

## Purpose
An end-to-end agent that turns completed A/B or multivariate test data into a standardized, decision-ready report (HTML + PDF) with deterministic statistics and LLM-assisted narrative.

## Stack
- **UI:** React + Vite + TypeScript
- **API:** FastAPI (Python 3.12)
- **Analytics:** pandas + SciPy (two-proportion z-test, confidence intervals)
- **Charts:** Matplotlib (PNG inlined into HTML)
- **Narrative:** OpenAI or Anthropic (optional; template fallback if no key)
- **PDF:** WeasyPrint in Docker; xhtml2pdf fallback
- **Jobs:** background threads + SQLite job store under `data/jobs`
- **Packaging:** Docker multi-stage build + docker-compose on port 8080

## Data flow
1. Browser uploads `.xlsx`/`.csv` and optional brief text.
2. API creates a job, stores the file, and runs the pipeline in a background thread.
3. **Ingest** detects `Test_Briefs` + `Daily_Data` (or best-effort schema mapping), normalizes dates/variants.
4. **Quality** flags duplicates, impossible rates, label aliases, missing fields, split imbalance.
5. **Stats** aggregates variants, computes lift/significance vs Control, chooses `implement|iterate|retest|investigate`.
6. **Charts** render conversion, lift, sample size, and device breakdown images.
7. **Narrative** asks the configured LLM for prose grounded in computed JSON, or uses a template.
8. **Report** renders a fixed-section HTML document; PDF is derived from the same HTML.
9. UI polls job status and embeds the HTML report; downloads use `/api/jobs/{id}/report.html|.pdf`.

## Hard boundary
The language model never invents metrics. All numbers and significance calls come from code. The same input yields the same statistical outputs.

## Key modules
| Module | Role |
|---|---|
| `backend/app/services/ingest.py` | File parsing & normalization |
| `backend/app/services/quality.py` | Data-quality flags |
| `backend/app/services/stats.py` | Lift, z-test, recommendation |
| `backend/app/services/charts.py` | Visualizations |
| `backend/app/services/narrative.py` | LLM / template prose |
| `backend/app/services/report_html.py` | Standalone HTML report |
| `backend/app/services/pipeline.py` | Job orchestration |
| `frontend/src/*` | Upload, settings, report view |
