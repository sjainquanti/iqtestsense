# Summary Note — Test Reporting Agent

## Approach
We separated **deterministic analytics** from **LLM narrative**. Ingest and SciPy-based significance tests produce reproducible numbers; an optional OpenAI/Claude call only writes executive summary, findings, business impact, and recommendations from those numbers. A Dockerized FastAPI + React UI lets judges upload Excel/CSV, watch background progress, view the report in-page, and download HTML/PDF.

## Assumptions
- Workbooks resemble the hackathon sample (`Test_Briefs` + `Daily_Data`) or a flat daily CSV with variant/visitors/conversions.
- Control is labeled (or aliasable to) `Control`; other arms map to `Variant B` / `Variant C` when aliases appear.
- Primary decision metric is conversion rate unless otherwise stated in the brief.
- Critical data-quality issues force an `investigate` recommendation rather than a ship call.

## Limitations
- Without an API key, narrative falls back to a template (still decision-ready, less polished prose).
- PDF rendering depends on WeasyPrint (Docker) or xhtml2pdf (fallback); complex CSS may differ slightly in PDF.
- Schema auto-detection covers common aliases but may need mapping for highly custom exports.
- Device-level significance tests are presented descriptively; primary call is overall vs Control.

## Possible next steps
- Segment-aware sequential testing and CUPED.
- Auth and multi-tenant job history.
- Direct connectors to experimentation platforms.
- Editable report sections with audit trail of overrides.
