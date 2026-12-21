from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd

from .ingest import Brief


@dataclass
class QualityFlag:
    code: str
    severity: str  # info | warning | critical
    message: str


@dataclass
class QualityReport:
    flags: list[QualityFlag] = field(default_factory=list)

    @property
    def critical_count(self) -> int:
        return sum(1 for f in self.flags if f.severity == "critical")

    @property
    def warning_count(self) -> int:
        return sum(1 for f in self.flags if f.severity == "warning")

    def to_dicts(self) -> list[dict]:
        return [{"code": f.code, "severity": f.severity, "message": f.message} for f in self.flags]


def _parse_split(planned: str, n_variants: int) -> list[float] | None:
    if not planned:
        return None
    parts = [p.strip() for p in str(planned).replace("%", "").split("/") if p.strip()]
    try:
        vals = [float(p) for p in parts]
    except Exception:
        return None
    if len(vals) != n_variants:
        return None
    total = sum(vals)
    if total <= 0:
        return None
    return [v / total for v in vals]


def assess_quality(
    daily: pd.DataFrame,
    brief: Brief,
    raw_variant_map: dict[str, str],
) -> QualityReport:
    flags: list[QualityFlag] = []

    # Inconsistent variant labels
    remaps = {raw: canon for raw, canon in raw_variant_map.items() if raw != canon}
    if remaps:
        detail = ", ".join(f"'{r}'→'{c}'" for r, c in sorted(remaps.items()))
        flags.append(
            QualityFlag(
                code="variant_label_aliases",
                severity="warning",
                message=f"Inconsistent variant labels were normalized: {detail}.",
            )
        )

    key_cols = ["date", "variant_raw", "device"]
    if all(c in daily.columns for c in key_cols):
        dup = daily.duplicated(subset=key_cols, keep=False)
        if dup.any():
            n = int(daily.loc[dup, key_cols].drop_duplicates().shape[0])
            flags.append(
                QualityFlag(
                    code="duplicate_rows",
                    severity="critical",
                    message=f"Found {int(dup.sum())} duplicate daily rows across {n} date/variant/device keys.",
                )
            )

    impossible = daily[
        daily["conversions"].notna()
        & daily["visitors"].notna()
        & (daily["conversions"] > daily["visitors"])
    ]
    if len(impossible):
        flags.append(
            QualityFlag(
                code="conversions_gt_visitors",
                severity="critical",
                message=f"{len(impossible)} row(s) have conversions greater than visitors (impossible rates).",
            )
        )

    atc_bad = daily[
        daily["add_to_cart"].notna()
        & daily["visitors"].notna()
        & (daily["add_to_cart"] > daily["visitors"])
    ]
    if len(atc_bad):
        flags.append(
            QualityFlag(
                code="atc_gt_visitors",
                severity="critical",
                message=f"{len(atc_bad)} row(s) have add-to-cart greater than visitors.",
            )
        )

    bounce_bad = daily[
        daily["bounces"].notna()
        & daily["visitors"].notna()
        & (daily["bounces"] > daily["visitors"])
    ]
    if len(bounce_bad):
        flags.append(
            QualityFlag(
                code="bounces_gt_visitors",
                severity="warning",
                message=f"{len(bounce_bad)} row(s) have bounces greater than visitors.",
            )
        )

    missing_bounces = int(daily["bounces"].isna().sum()) if "bounces" in daily.columns else 0
    if missing_bounces:
        flags.append(
            QualityFlag(
                code="missing_bounces",
                severity="warning",
                message=f"{missing_bounces} row(s) are missing bounce counts.",
            )
        )

    revenue_na_note = "not applicable" in (brief.secondary_metrics or "").lower()
    blank_rev = int(daily["revenue_usd"].isna().sum()) if "revenue_usd" in daily.columns else 0
    if blank_rev == len(daily) and len(daily):
        severity = "info" if revenue_na_note else "warning"
        flags.append(
            QualityFlag(
                code="revenue_all_blank",
                severity=severity,
                message="Revenue is blank for all rows"
                + (" (noted as not applicable in the brief)." if revenue_na_note else "."),
            )
        )

    # Traffic split vs planned
    totals = daily.groupby("variant", dropna=False)["visitors"].sum().sort_index()
    variants = list(totals.index)
    planned = _parse_split(brief.planned_split, len(variants))
    if planned and totals.sum() > 0:
        actual = (totals / totals.sum()).tolist()
        max_dev = max(abs(a - p) for a, p in zip(actual, planned))
        if max_dev > 0.08:
            actual_pct = " / ".join(f"{v}:{a*100:.1f}%" for v, a in zip(variants, actual))
            flags.append(
                QualityFlag(
                    code="traffic_split_imbalance",
                    severity="warning",
                    message=(
                        f"Observed traffic split differs from planned {brief.planned_split} "
                        f"(max deviation {max_dev*100:.1f}%). Actual: {actual_pct}."
                    ),
                )
            )

    # Missing days / sparse coverage for a variant
    if daily["date"].notna().any():
        dates = sorted(daily["date"].dropna().unique().tolist())
        for variant, g in daily.groupby("variant"):
            covered = set(g["date"].dropna().unique().tolist())
            missing_days = [d for d in dates if d not in covered]
            if missing_days and len(missing_days) >= max(1, len(dates) // 4):
                flags.append(
                    QualityFlag(
                        code="sparse_variant_days",
                        severity="warning",
                        message=f"{variant} is missing data on {len(missing_days)} of {len(dates)} days.",
                    )
                )

    # Underpowered heuristic
    if "Control" in totals.index:
        control_n = float(totals["Control"])
        if control_n < 1000:
            flags.append(
                QualityFlag(
                    code="low_sample_size",
                    severity="warning",
                    message=f"Control sample size is low (n={int(control_n)}), results may be underpowered.",
                )
            )

    if not flags:
        flags.append(
            QualityFlag(
                code="clean",
                severity="info",
                message="No material data-quality issues detected.",
            )
        )

    return QualityReport(flags=flags)
