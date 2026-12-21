# Summary Note — iQTestSense

**One page for judges · AI Hackathon 2026**

## Approach

We built a **decision-ready experiment reporting agent**, not a chatbot over spreadsheets.

1. **Deterministic core** — ingest, data-quality checks, conversion lift, and two-proportion z-tests run in code (pandas + SciPy). Recommendations (`implement` / `iterate` / `retest` / `investigate`) come from rules on those numbers.
2. **LLM as narrator only** — OpenAI or Claude optionally writes executive summary, findings, impact, and next-step prose from a JSON payload of *already computed* metrics. No key → grounded template narrative; the report still completes.
3. **Judge-friendly UX** — Dockerized FastAPI + React app: upload Excel/CSV, pick an experiment, watch progress, preview the report, download **HTML / Word / PDF** with experiment-name + timestamp filenames.

This separation keeps analytics reproducible while still delivering readable stakeholder language.

## Assumptions

- Input resembles the hackathon workbook (`Test_Briefs` + `Daily_Data`) or a flat daily table with variant / visitors / conversions.
- A Control arm exists (or aliases map to Control); other arms normalize to Variant B / C when needed.
- Primary decision metric is **conversion rate** unless the brief says otherwise.
- **Critical** data-quality issues block a ship call (`investigate`) even if lift looks attractive.
- 95% confidence is the default decision threshold unless the brief specifies otherwise.

## Limitations

- Schema auto-mapping covers common aliases; highly custom exports may need light remapping.
- Device charts are descriptive; the primary call is overall vs Control.
- PDF fidelity depends on Chromium availability in the environment (WeasyPrint / xhtml2pdf fallbacks are lower fidelity).
- LLM prose can vary across runs; **numbers and recommendation class do not**.
- Free cloud hosts may sleep when idle; local Docker is the most reliable judge path.

## Possible next steps

- Segment-aware testing, sequential peeking controls, and CUPED / variance reduction.
- Connectors to experimentation platforms (LaunchDarkly, Optimizely, in-house).
- Auth, multi-tenant history, and editable report sections with an audit trail.
- Stronger multivariate / interaction analysis beyond pairwise vs Control.

## Evidence packaged with this submission

| Item | Where |
|---|---|
| Runnable source | Repository root + `hackathon/SETUP.md` |
| Clean win report | `hackathon/sample-reports/EXP-001/` |
| Data-issue report | `hackathon/sample-reports/EXP-004/` |
| Architecture | `hackathon/ARCHITECTURE.md` |
| Demo script | `hackathon/DEMO.md` |
