from __future__ import annotations

import base64
import html
import re
from dataclasses import asdict
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from typing import Any

from jinja2 import Template
from markupsafe import Markup

from .charts import ChartBundle, charts_as_data_uris
from .ingest import Brief
from .narrative import Narrative
from .quality import QualityReport
from .stats import AnalysisResult

_ASSETS_DIR = Path(__file__).resolve().parents[1] / "assets"
_BOLD_RE = re.compile(r"\*\*(.+?)\*\*")


@lru_cache(maxsize=1)
def _iquanti_logo_data_uri() -> str:
    path = _ASSETS_DIR / "iquanti-logo.png"
    if not path.exists():
        return ""
    encoded = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:image/png;base64,{encoded}"


def _inline_markdown(text: str) -> str:
    """Escape HTML, then turn **bold** into <strong>."""
    escaped = html.escape(text or "")
    return _BOLD_RE.sub(r"<strong>\1</strong>", escaped)


def _paragraphs_html(text: str, css_class: str | None = None) -> Markup:
    """Split on blank lines into <p> tags; render **bold** as strong."""
    chunks = [c.strip() for c in re.split(r"\n\s*\n", text or "") if c.strip()]
    if not chunks:
        return Markup("")
    cls = f' class="{css_class}"' if css_class else ""
    return Markup("".join(f"<p{cls}>{_inline_markdown(c)}</p>" for c in chunks))

REPORT_CSS = """
:root {
  --ink: #2b2f38;
  --muted: #5c6470;
  --paper: #f7f7f9;
  --panel: #ffffff;
  --line: #e6e8ee;
  --accent: #f77e08;
  --navy: #001a4d;
  --good: #1f9d6a;
  --bad: #d64545;
  --warn: #d97706;
}
* { box-sizing: border-box; }
html, body {
  margin: 0;
  padding: 0;
  background: var(--paper);
  color: var(--ink);
  font-family: "Lato", Helvetica, Arial, sans-serif;
  line-height: 1.65;
  font-size: 15px;
  font-weight: 400;
  -webkit-font-smoothing: antialiased;
}
.page {
  max-width: 880px;
  margin: 0 auto;
  padding: 48px 28px 72px;
}
.report-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 18px;
}
.brand {
  letter-spacing: 0.08em;
  text-transform: uppercase;
  font-size: 11px;
  color: var(--accent);
  font-weight: 700;
  margin: 0;
}
.brand-logo {
  display: block;
  height: 28px;
  width: auto;
  max-width: 160px;
  object-fit: contain;
}
h1 {
  font-size: 30px;
  line-height: 1.2;
  margin: 0 0 14px;
  color: var(--navy);
  font-weight: 700;
  letter-spacing: -0.02em;
}
.lede {
  font-size: 16px;
  color: var(--muted);
  margin: 0 0 28px;
  max-width: 68ch;
  font-weight: 400;
  line-height: 1.7;
}
.meta {
  display: flex;
  flex-wrap: wrap;
  gap: 12px 22px;
  padding: 16px 0 22px;
  border-top: 1px solid var(--line);
  border-bottom: 1px solid var(--line);
  font-size: 13px;
  color: var(--muted);
  margin-bottom: 24px;
  line-height: 1.45;
}
.meta strong { color: var(--ink); font-weight: 700; }
.badge {
  display: inline-block;
  font-size: 11px;
  letter-spacing: 0.04em;
  text-transform: uppercase;
  padding: 6px 10px;
  border: 1px solid var(--line);
  background: var(--panel);
  border-radius: 999px;
  font-weight: 700;
}
.badge.implement { color: var(--good); border-color: #b7e8d2; background: #eefbf5; }
.badge.iterate { color: var(--warn); border-color: #fde68a; background: #fffbeb; }
.badge.retest { color: var(--navy); border-color: #cfd8ea; background: #f3f6fc; }
.badge.investigate { color: var(--bad); border-color: #f3c1c1; background: #fff1f1; }
.recommendation-box {
  margin: 0 0 28px;
  padding: 18px 20px;
  border: 1px solid #ffd7a8;
  border-left: 5px solid var(--accent);
  background: linear-gradient(180deg, #fff8f0 0%, #fff3e6 100%);
  border-radius: 10px;
  box-shadow: 0 1px 0 rgba(0, 26, 77, 0.04);
}
.recommendation-box.implement {
  border-color: #b7e8d2;
  border-left-color: var(--good);
  background: linear-gradient(180deg, #f3fcf8 0%, #eefbf5 100%);
}
.recommendation-box.iterate {
  border-color: #fde68a;
  border-left-color: var(--warn);
  background: linear-gradient(180deg, #fffbeb 0%, #fef3c7 100%);
}
.recommendation-box.retest {
  border-color: #cfd8ea;
  border-left-color: var(--navy);
  background: linear-gradient(180deg, #f7f9fd 0%, #f3f6fc 100%);
}
.recommendation-box.investigate {
  border-color: #f3c1c1;
  border-left-color: var(--bad);
  background: linear-gradient(180deg, #fff5f5 0%, #fff1f1 100%);
}
.recommendation-box .label {
  font-size: 11px;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--navy);
  font-weight: 700;
  margin: 0 0 8px;
}
.recommendation-box .decision-line {
  margin: 0 0 10px;
  font-size: 16px;
  color: var(--navy);
  font-weight: 700;
  line-height: 1.35;
}
.recommendation-box .body {
  margin: 0 0 10px;
  font-size: 14.5px;
  color: var(--ink);
  font-weight: 400;
  line-height: 1.65;
  max-width: 72ch;
}
.recommendation-box .body:last-child { margin-bottom: 0; }
section {
  margin: 36px 0;
}
h2 {
  font-size: 19px;
  margin: 0 0 14px;
  color: var(--navy);
  font-weight: 700;
  letter-spacing: -0.015em;
  line-height: 1.3;
}
h3 {
  font-size: 15px;
  margin: 20px 0 10px;
  color: var(--ink);
  font-weight: 700;
  line-height: 1.35;
}
p { margin: 0 0 12px; font-weight: 400; max-width: 72ch; }
ul { margin: 0 0 12px; padding-left: 1.25em; }
li { margin-bottom: 8px; font-weight: 400; line-height: 1.6; max-width: 72ch; }
table {
  width: 100%;
  border-collapse: collapse;
  font-size: 13px;
  background: var(--panel);
  line-height: 1.45;
}
th, td {
  text-align: left;
  padding: 11px 12px;
  border-bottom: 1px solid var(--line);
  vertical-align: top;
}
th {
  font-size: 10px;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--muted);
  font-weight: 700;
}
.num { text-align: right; font-variant-numeric: tabular-nums; }
.chart {
  margin: 16px 0 6px;
  background: var(--panel);
  border: 1px solid var(--line);
  border-radius: 12px;
  padding: 12px;
}
.chart img { width: 100%; height: auto; display: block; }
.chart-takeaway {
  margin: 0 0 18px;
  padding: 10px 14px;
  border-left: 3px solid var(--accent);
  background: #fffaf5;
  color: var(--ink);
  font-size: 13.5px;
  font-weight: 400;
  line-height: 1.55;
  border-radius: 0 8px 8px 0;
}
.chart-takeaway strong {
  color: var(--navy);
  font-weight: 700;
  letter-spacing: 0.02em;
}
.flag {
  font-size: 13.5px;
  padding: 11px 14px;
  border-left: 3px solid var(--line);
  margin-bottom: 8px;
  background: var(--panel);
  border-radius: 0 8px 8px 0;
  font-weight: 400;
  line-height: 1.55;
}
.flag.critical { border-left-color: var(--bad); }
.flag.warning { border-left-color: var(--warn); }
.flag.info { border-left-color: var(--accent); }
.footer {
  margin-top: 48px;
  padding-top: 16px;
  border-top: 1px solid var(--line);
  font-size: 12px;
  color: var(--muted);
  font-weight: 400;
  line-height: 1.5;
}
@media print {
  html, body {
    background: #ffffff !important;
    font-size: 11.5pt;
    line-height: 1.55;
    color: #1f2430;
  }
  .page { padding: 0; max-width: none; }
  .report-header { margin-bottom: 14px; }
  .brand-logo { height: 22px; max-width: 140px; }
  h1 { font-size: 22pt; margin-bottom: 10px; }
  h2 { font-size: 14pt; margin-bottom: 10px; }
  h3 { font-size: 11.5pt; }
  .lede { font-size: 11pt; color: #4b5563; }
  .meta { font-size: 9.5pt; gap: 10px 16px; margin-bottom: 16px; }
  p, li { font-size: 10.5pt; }
  table { font-size: 9.5pt; }
  th, td { padding: 8px 9px; }
  .recommendation-box {
    break-inside: avoid;
    page-break-inside: avoid;
    padding: 14px 16px;
    box-shadow: none;
  }
  .recommendation-box .decision-line { font-size: 12pt; }
  .recommendation-box .body { font-size: 10.5pt; }
  .chart {
    break-inside: avoid;
    page-break-inside: avoid;
    padding: 8px;
    margin: 12px 0 4px;
  }
  .chart-takeaway {
    break-inside: avoid;
    page-break-inside: avoid;
    font-size: 10pt;
    margin-bottom: 14px;
    background: #fff8f0;
  }
  section { break-inside: avoid; page-break-inside: avoid; }
  .flag { break-inside: avoid; page-break-inside: avoid; }
  .footer { font-size: 9pt; }
}
"""

REPORT_TEMPLATE = Template(
    """
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{{ brief.test_name or brief.test_id }} — iQTestSense</title>
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Lato:wght@400;700&display=swap" rel="stylesheet" />
  <style>{{ css }}</style>
</head>
<body>
  <article class="page">
    <header class="report-header">
      <div class="brand">iQTestSense</div>
      {% if iquanti_logo %}
      <img class="brand-logo" src="{{ iquanti_logo }}" alt="iQuanti" />
      {% endif %}
    </header>
    <h1>{{ brief.test_name or brief.test_id }}</h1>
    {{ executive_html }}

    <div class="meta">
      <div><strong>Test ID</strong><br />{{ brief.test_id }}</div>
      <div><strong>Type</strong><br />{{ brief.test_type or "A/B or multivariate" }}</div>
      <div><strong>Window</strong><br />{{ brief.start_date or "—" }} → {{ brief.end_date or "—" }}</div>
      <div><strong>Confidence</strong><br />{{ (analysis.confidence_level * 100)|round(0)|int }}%</div>
      <div><strong>Decision</strong><br /><span class="badge {{ analysis.recommendation }}">{{ analysis.recommendation }}</span></div>
    </div>

    <aside class="recommendation-box {{ analysis.recommendation }}">
      <div class="label">Recommended action</div>
      <p class="decision-line">{{ analysis.recommendation|capitalize }}{% if analysis.winner %} — ship {{ analysis.winner }}{% endif %}</p>
      {{ recommendations_html }}
    </aside>

    <section id="overview">
      <h2>1. Experiment Overview</h2>
      <p><strong>Objective.</strong> {{ brief.objective or "Not provided." }}</p>
      <p><strong>Hypothesis.</strong> {{ brief.hypothesis or "Not provided." }}</p>
      <p><strong>Audience.</strong> {{ brief.audience or "Not provided." }}</p>
      <p><strong>Variants.</strong> {{ brief.variants or variant_list }}</p>
      <p><strong>Planned split.</strong> {{ brief.planned_split or "Not provided." }}</p>
      <p><strong>Primary metric.</strong> {{ analysis.primary_metric }}</p>
      {% if brief.secondary_metrics %}<p><strong>Secondary metrics.</strong> {{ brief.secondary_metrics }}</p>{% endif %}
      {% if brief.free_text %}<p><strong>Analyst brief.</strong> {{ brief.free_text }}</p>{% endif %}
      {% if brief.notes %}<p><strong>Notes.</strong> {{ brief.notes }}</p>{% endif %}
    </section>

    <section id="performance">
      <h2>2. Performance Summary</h2>
      {% if charts.conversion_rate %}
      <div class="chart"><img alt="Conversion rate chart" src="{{ charts.conversion_rate }}" /></div>
      {% if takeaways.conversion_rate %}<p class="chart-takeaway"><strong>Takeaway —</strong> {{ takeaways.conversion_rate }}</p>{% endif %}
      {% endif %}
      <table>
        <thead>
          <tr>
            <th>Variant</th>
            <th class="num">Visitors</th>
            <th class="num">Conversions</th>
            <th class="num">Conv. Rate</th>
            <th class="num">ATC Rate</th>
            <th class="num">Bounce Rate</th>
            <th class="num">Revenue</th>
            <th class="num">AOV</th>
            <th class="num">Avg Session (s)</th>
          </tr>
        </thead>
        <tbody>
          {% for m in analysis.variant_metrics %}
          <tr>
            <td>{{ m.variant }}</td>
            <td class="num">{{ "{:,}".format(m.visitors) }}</td>
            <td class="num">{{ "{:,}".format(m.conversions) }}</td>
            <td class="num">{{ "%.2f"|format(m.conversion_rate * 100) }}%</td>
            <td class="num">{% if m.atc_rate is not none %}{{ "%.2f"|format(m.atc_rate * 100) }}%{% else %}—{% endif %}</td>
            <td class="num">{% if m.bounce_rate is not none %}{{ "%.2f"|format(m.bounce_rate * 100) }}%{% else %}—{% endif %}</td>
            <td class="num">{% if m.revenue_usd is not none %}${{ "%.2f"|format(m.revenue_usd) }}{% else %}—{% endif %}</td>
            <td class="num">{% if m.aov is not none %}${{ "%.2f"|format(m.aov) }}{% else %}—{% endif %}</td>
            <td class="num">{% if m.avg_session_seconds is not none %}{{ "%.1f"|format(m.avg_session_seconds) }}{% else %}—{% endif %}</td>
          </tr>
          {% endfor %}
        </tbody>
      </table>
      {% if charts.sample_size %}
      <div class="chart"><img alt="Sample size chart" src="{{ charts.sample_size }}" /></div>
      {% if takeaways.sample_size %}<p class="chart-takeaway"><strong>Takeaway —</strong> {{ takeaways.sample_size }}</p>{% endif %}
      {% endif %}
      {% if charts.device %}
      <h3>Device breakdown</h3>
      <div class="chart"><img alt="Device chart" src="{{ charts.device }}" /></div>
      {% if takeaways.device %}<p class="chart-takeaway"><strong>Takeaway —</strong> {{ takeaways.device }}</p>{% endif %}
      {% endif %}
    </section>

    <section id="stats">
      <h2>3. Statistical Analysis</h2>
      {% if charts.lift %}
      <div class="chart"><img alt="Lift chart" src="{{ charts.lift }}" /></div>
      {% if takeaways.lift %}<p class="chart-takeaway"><strong>Takeaway —</strong> {{ takeaways.lift }}</p>{% endif %}
      {% endif %}
      <table>
        <thead>
          <tr>
            <th>Variant</th>
            <th class="num">Abs. Lift</th>
            <th class="num">Rel. Lift</th>
            <th class="num">z</th>
            <th class="num">p-value</th>
            <th class="num">CI low</th>
            <th class="num">CI high</th>
            <th>Significant?</th>
          </tr>
        </thead>
        <tbody>
          {% for c in analysis.comparisons %}
          <tr>
            <td>{{ c.variant }}</td>
            <td class="num">{{ "%.2f"|format(c.absolute_lift * 100) }} pp</td>
            <td class="num">{{ "%.2f"|format(c.relative_lift * 100) }}%</td>
            <td class="num">{{ "%.3f"|format(c.z_stat) }}</td>
            <td class="num">{{ "%.4f"|format(c.p_value) }}</td>
            <td class="num">{{ "%.2f"|format(c.ci_low * 100) }} pp</td>
            <td class="num">{{ "%.2f"|format(c.ci_high * 100) }} pp</td>
            <td>{{ "Yes (" ~ c.direction ~ ")" if c.significant else "No" }}</td>
          </tr>
          {% endfor %}
        </tbody>
      </table>
      <p>Lift and significance are computed with a two-proportion z-test versus Control. Confidence intervals are for the absolute difference in conversion rates.</p>
    </section>

    <section id="findings">
      <h2>4. Key Findings &amp; Insights</h2>
      <ul>
        {% for item in key_findings_html %}
        <li>{{ item }}</li>
        {% endfor %}
      </ul>
    </section>

    <section id="impact">
      <h2>5. Business Impact</h2>
      {{ business_impact_html }}
    </section>

    <section id="recommendations">
      <h2>6. Recommendations &amp; Next Steps</h2>
      <aside class="recommendation-box {{ analysis.recommendation }}">
        <div class="label">Recommended action</div>
        <p class="decision-line">{{ analysis.recommendation|capitalize }}{% if analysis.winner %} — ship {{ analysis.winner }}{% endif %}</p>
        {{ recommendations_html }}
      </aside>
    </section>

    <section id="quality">
      <h2>7. Data Quality &amp; Limitations</h2>
      {% for f in quality_flags %}
      <div class="flag {{ f.severity }}"><strong>{{ f.severity|upper }}</strong> — {{ f.message }}</div>
      {% endfor %}
    </section>

    <div class="footer">
      Generated {{ generated_at }} · Narrative source: {{ narrative.source }} ·
      Calculations are deterministic for the same input; prose may vary when an LLM is configured.
    </div>
  </article>
</body>
</html>
"""
)


def export_basename(brief: Brief, when: datetime | None = None) -> str:
    """Build download filename stem: experiment name + timestamp."""
    raw = (brief.test_name or brief.test_id or "experiment").strip()
    slug = re.sub(r"[^\w\s-]+", "", raw, flags=re.UNICODE)
    slug = re.sub(r"[\s_]+", "-", slug).strip("-")
    slug = re.sub(r"-{2,}", "-", slug)
    if not slug:
        slug = "experiment"
    # Keep Windows-safe length for long experiment titles
    slug = slug[:80].rstrip("-")
    stamp = (when or datetime.now()).strftime("%Y%m%d-%H%M%S")
    return f"{slug}_{stamp}"


def render_report_html(
    brief: Brief,
    analysis: AnalysisResult,
    quality: QualityReport,
    narrative: Narrative,
    charts: ChartBundle | dict[str, str],
) -> str:
    if isinstance(charts, ChartBundle):
        images = charts.images
        takeaways = charts.takeaways
    else:
        images = charts
        takeaways = {}
    return REPORT_TEMPLATE.render(
        css=REPORT_CSS,
        brief=brief,
        analysis=analysis,
        narrative=narrative,
        charts=charts_as_data_uris(images),
        takeaways=takeaways,
        iquanti_logo=_iquanti_logo_data_uri(),
        executive_html=_paragraphs_html(narrative.executive_summary, "lede"),
        recommendations_html=_paragraphs_html(narrative.recommendations, "body"),
        business_impact_html=_paragraphs_html(narrative.business_impact),
        key_findings_html=[Markup(_inline_markdown(item)) for item in narrative.key_findings],
        quality_flags=quality.to_dicts(),
        variant_list=", ".join(m.variant for m in analysis.variant_metrics),
        generated_at=datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
    )


def analysis_payload(
    brief: Brief,
    analysis: AnalysisResult,
    quality: QualityReport,
    narrative: Narrative,
) -> dict[str, Any]:
    return {
        "brief": asdict(brief),
        "analysis": analysis.to_dict(),
        "quality": quality.to_dicts(),
        "narrative": asdict(narrative),
    }
