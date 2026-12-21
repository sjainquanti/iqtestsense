# iQTestSense

Dockerized AI hackathon solution: upload A/B or multivariate test results (Excel/CSV) plus an optional brief, run deterministic statistical analysis in the background, and view a polished report on the same page — downloadable as **HTML**, **Word**, or **PDF**.

**Hackathon submission pack (Word docs):** see [`hackathon/`](hackathon/) — start with `Submission-Pack-Index.docx`.

## Quick start (Docker)

```bash
cp .env.example .env
# Add OPENAI_API_KEY or ANTHROPIC_API_KEY to .env (optional but recommended for LLM narrative)

docker compose up --build
```

Open [http://localhost:8080](http://localhost:8080).

1. Upload `samples/AI Hackathon 2026 Raw Test Data 1.xlsx`
2. Pick an experiment (try `EXP-001` clean win, `EXP-004` messy data)
3. Click **Generate report**
4. Download HTML / Word / PDF from the report panel

Configure the LLM provider and API key anytime via **Settings** (stored under `data/settings.json`, not committed).
Paste the same OpenAI or Anthropic key you use elsewhere (Cursor does not expose account API keys to this app automatically). Without a key, the agent still runs end-to-end using a grounded template narrative.

## Local development (without Docker)

### Backend

```bash
# from repo root
uv venv .venv
uv pip install -r backend/requirements.txt
set PYTHONPATH=.
set DATA_DIR=./data
uv run uvicorn backend.app.main:app --reload --port 8080
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Vite proxies `/api` to port 8080. For a single-process demo, build the UI and let FastAPI serve it:

```bash
cd frontend && npm install && npm run build
set STATIC_DIR=./frontend/dist
uv run uvicorn backend.app.main:app --port 8080
```

### Tests

```bash
uv pip install -r backend/requirements.txt
uv run pytest
```

## What it produces
Fixed report sections required by the challenge:

1. Experiment Overview  
2. Performance Summary  
3. Statistical Analysis  
4. Key Findings & Insights  
5. Business Impact  
6. Recommendations & Next Steps  

Plus executive summary, charts, and data-quality flags.

## Temporary cloud hosting (no local tunnel)

The app is on GitHub: https://github.com/sjainquanti/iqtestsense

One-click deploy to Render (runs in their cloud, not on your laptop):

https://render.com/deploy?repo=https://github.com/sjainquanti/iqtestsense

1. Sign in to Render with GitHub  
2. Confirm the blueprint (`iqtestsense`, free plan, Docker)  
3. Optionally paste `OPENAI_API_KEY` / `ANTHROPIC_API_KEY`  
4. Deploy — you get a public `*.onrender.com` URL  

Free instances sleep after ~15 minutes idle and wake on the next request.

## Project layout

- Judge pack (Word): [hackathon/](hackathon/) — `SETUP.docx`, `ARCHITECTURE.docx`, `SUMMARY.docx`, `DEMO.docx`, sample reports
- Dev notes also under [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) and [docs/SUMMARY.md](docs/SUMMARY.md)
