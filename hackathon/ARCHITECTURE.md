# Architecture Overview — iQTestSense

## Purpose

An end-to-end **test reporting agent** that turns completed A/B or multivariate experiment data into a decision-ready report (HTML, PDF, Word) with:

- **Deterministic statistics** (pandas + SciPy)
- **Data-quality gates** that can block a ship call
- **Optional LLM narrative** grounded only in computed numbers
- A **Dockerized UI** for upload → progress → preview → download

## Design principle

```
Numbers from code  →  Prose from LLM (optional)  →  Fixed report template
```

The language model **never invents metrics**. The same input yields the same statistical outputs and recommendation class.

## Stack

| Layer | Choice |
|---|---|
| UI | React + Vite + TypeScript (iQuanti branding) |
| API | FastAPI (Python 3.12) |
| Analytics | pandas + SciPy (two-proportion z-test, CIs) |
| Charts | Matplotlib (PNG inlined / embedded) |
| Narrative | OpenAI or Anthropic (optional); template fallback |
| Reports | Jinja HTML → Chromium PDF; `python-docx` for Word |
| Jobs | Background threads + SQLite under `data/jobs` |
| Packaging | Multi-stage Dockerfile + docker-compose / Render |

## Data flow

```mermaid
flowchart LR
  A[Upload Excel/CSV + brief] --> B[Job queue]
  B --> C[Ingest & normalize]
  C --> D[Data quality]
  D --> E[Stats & recommendation]
  E --> F[Charts + takeaways]
  F --> G{LLM key?}
  G -->|yes| H[Grounded narrative]
  G -->|no| I[Template narrative]
  H --> J[HTML / PDF / Word]
  I --> J
  J --> K[Preview + downloads]
```

1. Browser uploads `.xlsx` / `.csv` and optional brief.
2. API creates a job and runs the pipeline in a background thread.
3. **Ingest** reads `Test_Briefs` + `Daily_Data` (or best-effort schema mapping).
4. **Quality** flags duplicates, impossible rates, label aliases, missing fields, split imbalance.
5. **Stats** aggregates variants, lift/significance vs Control → `implement | iterate | retest | investigate`.
6. **Charts** render conversion, lift, sample size, device views + one-line takeaways.
7. **Narrative** writes executive summary / findings / impact / recommendations from computed JSON only.
8. **Report** renders HTML (preview + download); PDF via headless Chromium; Word via structured DOCX.
9. UI polls status and embeds the HTML report.

## Tools & models

| Concern | Tool / model |
|---|---|
| File parse | openpyxl / pandas |
| Significance | SciPy two-proportion z-test |
| Visualization | Matplotlib |
| Narrative LLM | Configurable: OpenAI (`gpt-4o-mini` default) or Anthropic (`claude-3-5-haiku` default) |
| PDF | Chrome/Edge headless → WeasyPrint → xhtml2pdf |
| Word | python-docx |

## Key modules

| Module | Role |
|---|---|
| `backend/app/services/ingest.py` | Parsing & normalization |
| `backend/app/services/quality.py` | Data-quality flags |
| `backend/app/services/stats.py` | Lift, z-test, recommendation |
| `backend/app/services/charts.py` | Visualizations + takeaways |
| `backend/app/services/narrative.py` | LLM / template prose |
| `backend/app/services/report_html.py` | HTML report |
| `backend/app/services/report_pdf.py` | PDF export |
| `backend/app/services/report_docx.py` | Word export |
| `backend/app/services/pipeline.py` | Job orchestration |
| `frontend/src/*` | Upload, settings, report view |

## Recommendation policy (high level)

- Critical quality issues → **investigate**
- Clear significant win vs Control → **implement**
- Significant loss → **iterate**
- Underpowered / non-significant → **retest**

## Security & privacy notes for judges

- API keys stay in `.env` or local `data/settings.json` (gitignored).
- Job uploads stay under `data/jobs/` (gitignored).
- Cloud hosting (e.g. Render) runs a **remote copy** of the app — not a tunnel to a laptop.
