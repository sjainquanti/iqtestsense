# iQTestSense — Hackathon Submission Pack

**Product:** iQTestSense — *Beyond Numbers. Better Decisions.*  
**Repo:** https://github.com/sjainquanti/iqtestsense  
**Team / org context:** iQuanti experimentation analytics agent for AI Hackathon 2026

This folder is the **judge-facing submission pack**. It maps 1:1 to the official deliverables.

| Deliverable | Requirement | Location |
|---|---|---|
| Working solution | Source + setup so judges can run it (**must have**) | Repo root + [SETUP.md](SETUP.md) |
| Sample reports | ≥2 reports; one with data issues (**good to have**) | [sample-reports/](sample-reports/) |
| Architecture overview | Design, tools, models, data flow (**good to have**) | [ARCHITECTURE.md](ARCHITECTURE.md) |
| Demo | Live or recorded walkthrough ≤5 min (**good to have**) | [DEMO.md](DEMO.md) |
| Summary note | Approach, assumptions, limitations, next steps (**good to have**) | [SUMMARY.md](SUMMARY.md) |

## Quick paths for judges

1. **Run it:** follow [SETUP.md](SETUP.md) (Docker recommended, ~one command).
2. **Read a clean win:** open `sample-reports/EXP-001/report.html`.
3. **Read a messy-data case:** open `sample-reports/EXP-004/report.html`.
4. **Understand the agent:** [ARCHITECTURE.md](ARCHITECTURE.md).
5. **One-pager:** [SUMMARY.md](SUMMARY.md).
6. **Demo script:** [DEMO.md](DEMO.md).

## Experiments used in samples

| Test ID | Why it matters | Expected decision signal |
|---|---|---|
| **EXP-001** | Clean, significant conversion win | `implement` (ship Variant B) |
| **EXP-004** | Data-quality issues in the workbook | `investigate` (do not ship) |
