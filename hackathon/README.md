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
2. **Browse samples:** open any `sample-reports/EXP-00x/report.html` (all four experiments).
3. **Understand the agent:** [ARCHITECTURE.md](ARCHITECTURE.md).
4. **One-pager:** [SUMMARY.md](SUMMARY.md).
5. **Demo script:** [DEMO.md](DEMO.md).

## Experiments used in samples

| Test ID | Name | Why it matters | Decision |
|---|---|---|---|
| **EXP-001** | Checkout button redesign | Clean, significant conversion win | `implement` |
| **EXP-002** | Homepage hero message | Inconclusive / needs more evidence | `retest` |
| **EXP-003** | Pricing page layout | Significant underperformance vs Control | `iterate` |
| **EXP-004** | Short sign-up form | Data-quality issues in the workbook | `investigate` |
