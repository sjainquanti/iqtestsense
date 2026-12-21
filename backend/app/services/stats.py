from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Literal

import numpy as np
import pandas as pd
from scipy import stats

from .ingest import Brief
from .quality import QualityReport

Recommendation = Literal["implement", "iterate", "retest", "investigate"]


@dataclass
class VariantMetrics:
    variant: str
    visitors: int
    conversions: int
    conversion_rate: float
    add_to_cart: float | None
    atc_rate: float | None
    revenue_usd: float | None
    aov: float | None
    rpv: float | None
    bounces: float | None
    bounce_rate: float | None
    total_session_seconds: float | None
    avg_session_seconds: float | None


@dataclass
class ComparisonResult:
    variant: str
    control_rate: float
    variant_rate: float
    absolute_lift: float
    relative_lift: float
    z_stat: float
    p_value: float
    significant: bool
    confidence_level: float
    ci_low: float
    ci_high: float
    direction: str  # win | lose | flat


@dataclass
class AnalysisResult:
    variant_metrics: list[VariantMetrics]
    comparisons: list[ComparisonResult]
    device_breakdown: list[dict[str, Any]]
    recommendation: Recommendation
    recommendation_rationale: str
    primary_metric: str
    winner: str | None
    confidence_level: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "variant_metrics": [asdict(v) for v in self.variant_metrics],
            "comparisons": [asdict(c) for c in self.comparisons],
            "device_breakdown": self.device_breakdown,
            "recommendation": self.recommendation,
            "recommendation_rationale": self.recommendation_rationale,
            "primary_metric": self.primary_metric,
            "winner": self.winner,
            "confidence_level": self.confidence_level,
        }


def _safe_rate(num: float, den: float) -> float | None:
    if den is None or den <= 0 or num is None or np.isnan(num) or np.isnan(den):
        return None
    return float(num / den)


def aggregate_variants(daily: pd.DataFrame) -> pd.DataFrame:
    """Deduplicate exact duplicate rows then sum metrics by variant."""
    work = daily.copy()
    subset = [c for c in ["date", "variant", "device", "visitors", "conversions"] if c in work.columns]
    work = work.drop_duplicates(subset=subset, keep="first")
    agg = (
        work.groupby("variant", dropna=False)
        .agg(
            visitors=("visitors", "sum"),
            conversions=("conversions", "sum"),
            add_to_cart=("add_to_cart", "sum"),
            revenue_usd=("revenue_usd", "sum"),
            bounces=("bounces", "sum"),
            total_session_seconds=("total_session_seconds", "sum"),
        )
        .reset_index()
    )
    return agg


def _metrics_from_row(row: pd.Series) -> VariantMetrics:
    visitors = float(row["visitors"] or 0)
    conversions = float(row["conversions"] or 0)
    atc = float(row["add_to_cart"]) if pd.notna(row.get("add_to_cart")) else None
    revenue = float(row["revenue_usd"]) if pd.notna(row.get("revenue_usd")) else None
    bounces = float(row["bounces"]) if pd.notna(row.get("bounces")) else None
    sess = float(row["total_session_seconds"]) if pd.notna(row.get("total_session_seconds")) else None
    return VariantMetrics(
        variant=str(row["variant"]),
        visitors=int(round(visitors)),
        conversions=int(round(conversions)),
        conversion_rate=float(conversions / visitors) if visitors else 0.0,
        add_to_cart=atc,
        atc_rate=_safe_rate(atc, visitors) if atc is not None else None,
        revenue_usd=revenue,
        aov=_safe_rate(revenue, conversions) if revenue is not None else None,
        rpv=_safe_rate(revenue, visitors) if revenue is not None else None,
        bounces=bounces,
        bounce_rate=_safe_rate(bounces, visitors) if bounces is not None else None,
        total_session_seconds=sess,
        avg_session_seconds=_safe_rate(sess, visitors) if sess is not None else None,
    )


def two_proportion_ztest(
    successes_a: float,
    n_a: float,
    successes_b: float,
    n_b: float,
) -> tuple[float, float]:
    """Two-sided two-proportion z-test. Returns (z, p_value)."""
    if min(n_a, n_b) <= 0:
        return 0.0, 1.0
    p1 = successes_a / n_a
    p2 = successes_b / n_b
    p_pool = (successes_a + successes_b) / (n_a + n_b)
    se = np.sqrt(p_pool * (1 - p_pool) * (1 / n_a + 1 / n_b))
    if se == 0:
        return 0.0, 1.0
    z = (p2 - p1) / se
    p = float(2 * stats.norm.sf(abs(z)))
    return float(z), p


def difference_ci(
    successes_a: float,
    n_a: float,
    successes_b: float,
    n_b: float,
    confidence: float,
) -> tuple[float, float]:
    p1 = successes_a / n_a if n_a else 0.0
    p2 = successes_b / n_b if n_b else 0.0
    se = np.sqrt(p1 * (1 - p1) / n_a + p2 * (1 - p2) / n_b) if n_a and n_b else 0.0
    z = float(stats.norm.ppf(0.5 + confidence / 2))
    diff = p2 - p1
    return float(diff - z * se), float(diff + z * se)


def compare_to_control(
    control: VariantMetrics,
    variant: VariantMetrics,
    confidence: float,
) -> ComparisonResult:
    z, p = two_proportion_ztest(
        control.conversions, control.visitors, variant.conversions, variant.visitors
    )
    abs_lift = variant.conversion_rate - control.conversion_rate
    rel_lift = (
        abs_lift / control.conversion_rate if control.conversion_rate > 0 else 0.0
    )
    ci_low, ci_high = difference_ci(
        control.conversions,
        control.visitors,
        variant.conversions,
        variant.visitors,
        confidence,
    )
    alpha = 1 - confidence
    significant = p < alpha
    if significant and abs_lift > 0:
        direction = "win"
    elif significant and abs_lift < 0:
        direction = "lose"
    else:
        direction = "flat"
    return ComparisonResult(
        variant=variant.variant,
        control_rate=control.conversion_rate,
        variant_rate=variant.conversion_rate,
        absolute_lift=float(abs_lift),
        relative_lift=float(rel_lift),
        z_stat=float(z),
        p_value=float(p),
        significant=significant,
        confidence_level=confidence,
        ci_low=float(ci_low),
        ci_high=float(ci_high),
        direction=direction,
    )


def device_breakdown(daily: pd.DataFrame) -> list[dict[str, Any]]:
    work = daily.copy()
    subset = [c for c in ["date", "variant", "device", "visitors", "conversions"] if c in work.columns]
    work = work.drop_duplicates(subset=subset, keep="first")
    rows = []
    for (variant, device), g in work.groupby(["variant", "device"], dropna=False):
        visitors = float(g["visitors"].sum())
        conversions = float(g["conversions"].sum())
        rows.append(
            {
                "variant": str(variant),
                "device": str(device),
                "visitors": int(round(visitors)),
                "conversions": int(round(conversions)),
                "conversion_rate": (conversions / visitors) if visitors else 0.0,
            }
        )
    return rows


def choose_recommendation(
    comparisons: list[ComparisonResult],
    quality: QualityReport,
) -> tuple[Recommendation, str, str | None]:
    if quality.critical_count > 0:
        return (
            "investigate",
            "Critical data-quality issues were detected. Validate the dataset before acting on the test outcome.",
            None,
        )

    wins = [c for c in comparisons if c.direction == "win"]
    losses = [c for c in comparisons if c.direction == "lose"]

    if len(wins) == 1 and not losses:
        w = wins[0]
        return (
            "implement",
            f"{w.variant} shows a statistically significant improvement vs Control "
            f"(relative lift {w.relative_lift*100:.2f}%, p={w.p_value:.4f}).",
            w.variant,
        )
    if len(wins) > 1:
        best = max(wins, key=lambda c: c.relative_lift)
        return (
            "implement",
            f"Multiple variants beat Control; {best.variant} has the strongest significant lift "
            f"({best.relative_lift*100:.2f}%).",
            best.variant,
        )
    if losses and not wins:
        worst = min(losses, key=lambda c: c.relative_lift)
        return (
            "iterate",
            f"{worst.variant} significantly underperformed Control "
            f"(relative lift {worst.relative_lift*100:.2f}%). Iterate on the experience rather than shipping it.",
            "Control",
        )
    if comparisons and all(c.direction == "flat" for c in comparisons):
        return (
            "retest",
            "No variant reached statistical significance vs Control at the configured confidence level. "
            "Consider a longer run, a larger sample, or a stronger treatment.",
            None,
        )
    return (
        "investigate",
        "Mixed or incomplete evidence; review secondary metrics and segments before deciding.",
        None,
    )


def analyze(daily: pd.DataFrame, brief: Brief, quality: QualityReport) -> AnalysisResult:
    agg = aggregate_variants(daily)
    metrics = [_metrics_from_row(row) for _, row in agg.iterrows()]
    by_name = {m.variant: m for m in metrics}

    control = by_name.get("Control")
    if control is None:
        # fall back to first variant as control
        control = metrics[0]
        metrics = metrics  # keep labels as-is

    confidence = brief.confidence_level or 0.95
    comparisons: list[ComparisonResult] = []
    for m in metrics:
        if m.variant == control.variant:
            continue
        comparisons.append(compare_to_control(control, m, confidence))

    recommendation, rationale, winner = choose_recommendation(comparisons, quality)
    return AnalysisResult(
        variant_metrics=metrics,
        comparisons=comparisons,
        device_breakdown=device_breakdown(daily),
        recommendation=recommendation,
        recommendation_rationale=rationale,
        primary_metric=brief.primary_metric or "Conversion rate",
        winner=winner,
        confidence_level=confidence,
    )
