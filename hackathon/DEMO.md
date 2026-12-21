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
| 0:30–1:00 | Upload | Upload the sample workbook. Show all four experiments in the picker. Select **EXP-001**. Click **Generate report**. |
| 1:00–2:00 | Clean win | Preview: decision badge, **Recommended action** box, chart takeaways. Note downloads (HTML / Word / PDF). |
| 2:00–3:15 | Contrast cases | Briefly open pre-baked **EXP-002** (`retest`), **EXP-003** (`iterate`), then live or static **EXP-004** (`investigate` + quality flags). |
| 3:15–4:15 | Architecture | ingest → quality → stats → charts → narrative → HTML/PDF/Word. “LLM never invents metrics.” |
| 4:15–5:00 | Close | Point judges to `hackathon/` pack — samples for all four experiments. |

## Spoken talking points (optional)

- “Same input → same statistical result.”
- “Critical quality issues force investigate, not implement.”
- “Exports: HTML for sharing in-browser, Word for stakeholders, PDF for freeze-frame.”
- “No laptop tunnel required for cloud demos — deploy from GitHub to Render if needed.”

## Recording checklist

- [ ] Close unrelated desktop notifications  
- [ ] Use a 1280×720+ window; zoom browser to ~110% if needed  
- [ ] Mention all four experiments (implement / retest / iterate / investigate)  
- [ ] End on EXP-004 recommendation box + quality flags  
- [ ] Save recording as `hackathon/demo/iQTestSense-demo.mp4` *(add when you record — optional in git)*  

## If live demo fails

Open pre-baked reports instead:

1. `hackathon/sample-reports/EXP-001/report.html` — implement  
2. `hackathon/sample-reports/EXP-002/report.html` — retest  
3. `hackathon/sample-reports/EXP-003/report.html` — iterate  
4. `hackathon/sample-reports/EXP-004/report.html` — investigate 
