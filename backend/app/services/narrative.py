from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from typing import Any

from ..config import AppSettings
from .ingest import Brief
from .quality import QualityReport
from .stats import AnalysisResult


@dataclass
class Narrative:
    executive_summary: str
    key_findings: list[str]
    business_impact: str
    recommendations: str
    source: str  # llm | template


def _pct(x: float, digits: int = 2) -> str:
    return f"{x * 100:.{digits}f}%"


def _strip_recommendation_label(text: str) -> str:
    """Drop a leading 'Recommendation: X.' label (with optional markdown bold)."""
    cleaned = re.sub(
        r"^\s*\*{0,2}\s*Recommendation:\s*[A-Za-z]+\.?\s*\*{0,2}\s*",
        "",
        text or "",
        count=1,
        flags=re.IGNORECASE,
    )
    return cleaned.strip() or (text or "").strip()


def _strip_decision_from_summary(text: str) -> str:
    """Remove decision language that now lives in the recommendation callout."""
    cleaned = re.split(
        r"(?i)\bRecommended action\b|\bRecommendation:\b",
        text or "",
        maxsplit=1,
    )[0].strip()
    if not cleaned:
        return (text or "").strip()
    if cleaned[-1] not in ".!?":
        cleaned += "."
    return cleaned


def _template_narrative(brief: Brief, analysis: AnalysisResult, quality: QualityReport) -> Narrative:
    comps = analysis.comparisons
    findings: list[str] = []
    for c in comps:
        sig = "statistically significant" if c.significant else "not statistically significant"
        findings.append(
            f"{c.variant} conversion rate {_pct(c.variant_rate)} vs Control {_pct(c.control_rate)} "
            f"(relative lift {_pct(c.relative_lift)}, p={c.p_value:.4f}) — {sig}."
        )
    if quality.critical_count:
        findings.append(
            f"{quality.critical_count} critical data-quality issue(s) limit confidence in a ship decision."
        )
    for flag in quality.flags:
        if flag.code != "clean" and flag.severity in {"warning", "critical"}:
            findings.append(flag.message)

    if not findings:
        findings.append("Insufficient comparison data to extract findings.")

    executive = (
        f"{brief.test_name or brief.test_id} was evaluated against the primary metric "
        f"“{analysis.primary_metric}” at {analysis.confidence_level*100:.0f}% confidence."
    )

    impact = (
        "If implemented, the observed conversion change would flow into downstream revenue and "
        "experience quality, subject to the caveats above. "
        "Treat secondary metrics (bounce, engagement, add-to-cart, revenue) as guardrails when rolling out."
    )
    if analysis.recommendation == "investigate":
        impact = (
            "Business impact should not be projected until data-quality issues are resolved "
            "and the analysis is re-run on a trusted dataset."
        )
    elif analysis.recommendation == "retest":
        impact = (
            "Current evidence does not support a material business change. "
            "A null or underpowered result means opportunity cost of shipping is high relative to learning value."
        )
    elif analysis.recommendation == "iterate":
        impact = (
            "Shipping the underperforming treatment would likely reduce conversions versus Control. "
            "Preserve Control and redesign the variant based on segment and secondary-metric clues."
        )

    rec = (
        f"{analysis.recommendation_rationale}\n\n"
        "Next steps should preserve the same primary metric definition and traffic allocation "
        "so follow-up tests remain comparable."
    )
    return Narrative(
        executive_summary=executive,
        key_findings=findings[:8],
        business_impact=impact,
        recommendations=rec,
        source="template",
    )


def _payload_for_llm(brief: Brief, analysis: AnalysisResult, quality: QualityReport) -> dict[str, Any]:
    return {
        "brief": asdict(brief),
        "analysis": analysis.to_dict(),
        "quality_flags": quality.to_dicts(),
        "instruction": (
            "Write grounded narrative for an experiment report. "
            "Do not invent metrics. Use only provided numbers. "
            "executive_summary: one or two sentences on what was evaluated and the primary metric; "
            "do NOT include the recommended action, winner, or decision rationale "
            "(those appear in a separate callout). "
            "recommendations: decision rationale and follow-up guidance only; "
            "do NOT repeat 'Recommendation: X' or use markdown asterisks; "
            "put the 'Next steps...' sentence in a new paragraph after a blank line. "
            "Return strict JSON with keys: executive_summary (string), "
            "key_findings (array of strings), business_impact (string), recommendations (string)."
        ),
    }


def _call_openai(settings: AppSettings, payload: dict[str, Any]) -> dict[str, Any]:
    from openai import OpenAI

    client = OpenAI(api_key=settings.api_key)
    model = settings.model or settings.openai_model
    resp = client.chat.completions.create(
        model=model,
        temperature=0.2,
        response_format={"type": "json_object"},
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a senior experimentation analyst. "
                    "Be concise, decision-oriented, and strictly factual."
                ),
            },
            {"role": "user", "content": json.dumps(payload)},
        ],
    )
    return json.loads(resp.choices[0].message.content or "{}")


def _call_anthropic(settings: AppSettings, payload: dict[str, Any]) -> dict[str, Any]:
    from anthropic import Anthropic

    client = Anthropic(api_key=settings.api_key)
    model = settings.model or settings.anthropic_model
    resp = client.messages.create(
        model=model,
        max_tokens=1200,
        temperature=0.2,
        system=(
            "You are a senior experimentation analyst. "
            "Be concise, decision-oriented, and strictly factual. "
            "Respond with JSON only."
        ),
        messages=[{"role": "user", "content": json.dumps(payload)}],
    )
    text = "".join(block.text for block in resp.content if getattr(block, "type", "") == "text")
    # strip fences if any
    text = text.strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.startswith("json"):
            text = text[4:].strip()
    return json.loads(text)


def generate_narrative(
    brief: Brief,
    analysis: AnalysisResult,
    quality: QualityReport,
    settings: AppSettings,
) -> Narrative:
    fallback = _template_narrative(brief, analysis, quality)
    if not settings.api_key:
        return fallback

    payload = _payload_for_llm(brief, analysis, quality)
    try:
        if settings.provider == "anthropic":
            data = _call_anthropic(settings, payload)
        else:
            data = _call_openai(settings, payload)
        findings = data.get("key_findings") or fallback.key_findings
        if isinstance(findings, str):
            findings = [findings]
        recommendations = str(data.get("recommendations") or fallback.recommendations)
        recommendations = _strip_recommendation_label(recommendations)
        return Narrative(
            executive_summary=_strip_decision_from_summary(
                str(data.get("executive_summary") or fallback.executive_summary)
            ),
            key_findings=[str(x) for x in findings][:10],
            business_impact=str(data.get("business_impact") or fallback.business_impact),
            recommendations=recommendations,
            source="llm",
        )
    except Exception:
        return fallback
