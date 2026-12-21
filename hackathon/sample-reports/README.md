# Sample Reports

Two generated reports from **different experiments** in the same hackathon workbook  
(`samples/AI Hackathon 2026 Raw Test Data 1.xlsx`).

| Folder | Experiment | Dataset character | Decision | Formats |
|---|---|---|---|---|
| [EXP-001/](EXP-001/) | Checkout button redesign | Clean traffic & conversions; significant lift | **implement** | HTML, PDF, Word |
| [EXP-004/](EXP-004/) | (workbook EXP-004) | Data-quality issues (duplicates / anomalies) | **investigate** | HTML, PDF, Word |

## How to open

- **HTML:** open `report.html` in any browser (charts are inlined).  
- **PDF / Word:** open with a PDF reader or Microsoft Word / LibreOffice.

## How to regenerate

From the repo root (with the Python venv installed):

```bash
python scripts/generate_samples.py
# then copy samples/outputs/EXP-00x/report.* into these folders
```

Or generate live in the UI and download from the report toolbar.
