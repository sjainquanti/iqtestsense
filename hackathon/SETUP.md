# Working Solution — Setup Instructions

Judges can run iQTestSense end-to-end from this repository. **Docker is the recommended path.**

## Prerequisites

- Docker Desktop (or Docker Engine + Compose v2)
- Optional: OpenAI or Anthropic API key (for LLM narrative; template fallback works without a key)
- Optional (local non-Docker): Python 3.12+, Node 20+, [uv](https://github.com/astral-sh/uv)

## 1. Clone

```bash
git clone https://github.com/sjainquanti/iqtestsense.git
cd iqtestsense
git checkout feature/hackathon-test-reporting-agent
```

## 2. Configure environment (optional)

```bash
cp .env.example .env
```

Edit `.env` if you want LLM-written narrative:

```
OPENAI_API_KEY=sk-...
# or
ANTHROPIC_API_KEY=sk-ant-...
```

You can also set the key later in the UI **Settings** panel (stored under `data/settings.json`, not committed).

## 3. Start the app

```bash
docker compose up --build
```

Open **http://localhost:8080**.

## 4. Generate a report (happy path)

1. Upload `samples/AI Hackathon 2026 Raw Test Data 1.xlsx`
2. Select any experiment (**EXP-001** … **EXP-004**)
3. Optionally paste a short analyst brief
4. Click **Generate report**
5. Preview in-page; download **HTML**, **Word**, or **PDF**

Expected signals:

| Experiment | Decision |
|---|---|
| EXP-001 | `implement` — ship Variant B |
| EXP-002 | `retest` — inconclusive |
| EXP-003 | `iterate` — treatment underperforms |
| EXP-004 | `investigate` — critical data-quality issues |

## 5. Pre-generated samples (no run required)

If you only want to review outputs, open:

- `hackathon/sample-reports/EXP-001/` — implement  
- `hackathon/sample-reports/EXP-002/` — retest  
- `hackathon/sample-reports/EXP-003/` — iterate  
- `hackathon/sample-reports/EXP-004/` — investigate  

Each folder has `report.html`, `report.pdf`, and `report.docx`.

## Local development (without Docker)

### Backend

```bash
uv venv .venv
uv pip install -r backend/requirements.txt
# Windows PowerShell
$env:PYTHONPATH = "."
$env:DATA_DIR = "./data"
$env:STATIC_DIR = "./frontend/dist"
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8080
```

### Frontend (dev proxy)

```bash
cd frontend
npm install
npm run dev
```

Or build once and serve from FastAPI:

```bash
cd frontend && npm install && npm run build
# then start uvicorn with STATIC_DIR=./frontend/dist
```

### Tests

```bash
uv run pytest
```

## Cloud demo (optional)

Public deploy (runs on Render, not a tunnel to a laptop):

https://render.com/deploy?repo=https://github.com/sjainquanti/iqtestsense

Use Blueprint path **`render.yaml`** (leave blank or set explicitly — not `docker-compose.yml`).

## Troubleshooting

| Issue | Fix |
|---|---|
| App starts but UI is blank | Rebuild frontend (`npm run build`) or use Docker image which builds UI in-stage |
| PDF looks wrong / missing | Chromium/Edge headless is preferred; WeasyPrint / xhtml2pdf are fallbacks |
| LLM narrative missing | Add key in Settings or `.env`; template narrative still produces a full report |
| Port 8080 in use | Stop the other process or change the compose port mapping |

## What “done” looks like

- Upload → background job → in-page report  
- Fixed sections: Overview, Performance, Stats, Findings, Impact, Recommendations, Data Quality  
- Downloads: HTML + Word + PDF with experiment-name + timestamp filenames  
