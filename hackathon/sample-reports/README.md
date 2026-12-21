# Sample Reports

Generated reports for **all four experiments** in the hackathon workbook  
(`samples/AI Hackathon 2026 Raw Test Data 1.xlsx`).

| Folder | Experiment | Character | Decision | Formats |
|---|---|---|---|---|
| [EXP-001/](EXP-001/) | Checkout button redesign | Clean significant win | **implement** | HTML, PDF, Word |
| [EXP-002/](EXP-002/) | Homepage hero message | Underpowered / inconclusive | **retest** | HTML, PDF, Word |
| [EXP-003/](EXP-003/) | Pricing page layout | Significant loss vs Control | **iterate** | HTML, PDF, Word |
| [EXP-004/](EXP-004/) | Short sign-up form | Data-quality issues | **investigate** | HTML, PDF, Word |

Together these cover every recommendation class the agent can emit.

## How to open

- **HTML:** open `report.html` in any browser (charts are inlined).  
- **PDF / Word:** open with a PDF reader or Microsoft Word / LibreOffice.

## How to regenerate

From the repo root:

```bash
python scripts/generate_samples.py
```

This writes to `samples/outputs/EXP-00x/` and copies into `hackathon/sample-reports/EXP-00x/`.
