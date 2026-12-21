# Demo Walkthrough (≤ 5 minutes)

Use this script for a **live demo** or a **screen recording**. Target length: **3–5 minutes**.

## Props

- App running at http://localhost:8080 (`docker compose up --build`)
- File: `samples/AI Hackathon 2026 Raw Test Data 1.xlsx`
- Optional: OpenAI/Anthropic key already set in **Settings** (or skip and note template narrative)

## Suggested timing

| Time | Beat | What to show / say |
|---|---|---|
| 0:00–0:30 | Hook | “iQTestSense turns finished A/B data into a decision-ready report — numbers from code, prose from an optional LLM.” Point to iQuanti branding. |
| 0:30–1:15 | Upload | Upload the sample workbook. Show experiment picker. Select **EXP-001**. Mention optional brief. Click **Generate report**. |
| 1:15–2:15 | Clean win | When ready: preview. Call out meta (confidence, decision badge), **Recommended action** box, chart **takeaways**, stats table. Download HTML or PDF briefly. |
| 2:15–3:30 | Data issues | New run with **EXP-004**. Show `investigate`, quality flags, and why we refuse to ship on bad data. |
| 3:30–4:30 | Architecture (30–45s) | One sentence: ingest → quality → stats → charts → narrative → HTML/PDF/Word. “LLM never invents metrics.” |
| 4:30–5:00 | Close | Point judges to `hackathon/` pack: setup, samples, architecture, summary. |

## Spoken talking points (optional)

- “Same input → same statistical result.”
- “Critical quality issues force investigate, not implement.”
- “Exports: HTML for sharing in-browser, Word for stakeholders, PDF for freeze-frame.”
- “No laptop tunnel required for cloud demos — deploy from GitHub to Render if needed.”

## Recording checklist

- [ ] Close unrelated desktop notifications  
- [ ] Use a 1280×720+ window; zoom browser to ~110% if needed  
- [ ] Show both EXP-001 and EXP-004  
- [ ] End on the recommendation box + quality section for EXP-004  
- [ ] Save recording as `hackathon/demo/iQTestSense-demo.mp4` *(add the file when you record — not required in git)*  

## If live demo fails

Open pre-baked reports instead:

1. `hackathon/sample-reports/EXP-001/report.html`  
2. `hackathon/sample-reports/EXP-004/report.html`  

Then walk the same narrative using static files.
