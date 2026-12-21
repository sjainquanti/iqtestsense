from __future__ import annotations

import base64
import io
from dataclasses import dataclass

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from .stats import AnalysisResult


@dataclass
class ChartBundle:
    images: dict[str, str]
    takeaways: dict[str, str]


def _fig_to_b64(fig: plt.Figure) -> str:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=150, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def _style_axes(ax: plt.Axes) -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.tick_params(colors="#2b2f38", labelsize=9)
    ax.yaxis.label.set_color("#2b2f38")
    ax.xaxis.label.set_color("#2b2f38")
    ax.title.set_color("#001a4d")
    ax.title.set_fontsize(12)
    ax.title.set_fontweight("bold")


def build_chart_takeaways(analysis: AnalysisResult) -> dict[str, str]:
    by_name = {m.variant: m for m in analysis.variant_metrics}
    control = by_name.get("Control") or (analysis.variant_metrics[0] if analysis.variant_metrics else None)
    takeaways: dict[str, str] = {}

    if analysis.variant_metrics:
        best = max(analysis.variant_metrics, key=lambda m: m.conversion_rate)
        if control and best.variant != control.variant:
            takeaways["conversion_rate"] = (
                f"{best.variant} leads on conversion rate at {best.conversion_rate*100:.2f}% "
                f"versus Control at {control.conversion_rate*100:.2f}%."
            )
        else:
            takeaways["conversion_rate"] = (
                f"Control holds the highest conversion rate at {best.conversion_rate*100:.2f}%."
            )

    if analysis.comparisons:
        top = max(analysis.comparisons, key=lambda c: abs(c.relative_lift))
        sig = "and is statistically significant" if top.significant else "but is not statistically significant"
        takeaways["lift"] = (
            f"{top.variant} shows {top.relative_lift*100:+.2f}% relative lift vs Control {sig} "
            f"(p={top.p_value:.4f})."
        )

    totals = {m.variant: m.visitors for m in analysis.variant_metrics}
    if totals:
        total = sum(totals.values()) or 1
        shares = {k: v / total for k, v in totals.items()}
        spread = max(shares.values()) - min(shares.values())
        if spread < 0.05:
            takeaways["sample_size"] = (
                f"Sample sizes are well balanced across variants (total n={total:,})."
            )
        else:
            leader = max(shares, key=shares.get)
            takeaways["sample_size"] = (
                f"Traffic is uneven — {leader} has the largest share "
                f"({shares[leader]*100:.1f}% of {total:,} visitors)."
            )

    devices = sorted({d["device"] for d in analysis.device_breakdown})
    if len(devices) > 1 and devices != ["All"] and control:
        # Find device with largest absolute CR gap between best non-control and control
        best_gap = None
        for device in devices:
            control_row = next(
                (
                    r
                    for r in analysis.device_breakdown
                    if r["variant"] == control.variant and r["device"] == device
                ),
                None,
            )
            if not control_row:
                continue
            for r in analysis.device_breakdown:
                if r["device"] != device or r["variant"] == control.variant:
                    continue
                gap = r["conversion_rate"] - control_row["conversion_rate"]
                item = (abs(gap), gap, r["variant"], device)
                if best_gap is None or item[0] > best_gap[0]:
                    best_gap = item
        if best_gap:
            _, gap, variant, device = best_gap
            takeaways["device"] = (
                f"The clearest device pattern is on {device}: {variant} differs from Control "
                f"by {gap*100:+.2f} percentage points."
            )

    return takeaways


def build_charts(analysis: AnalysisResult) -> ChartBundle:
    images: dict[str, str] = {}
    variants = [m.variant for m in analysis.variant_metrics]
    rates = [m.conversion_rate * 100 for m in analysis.variant_metrics]
    visitors = [m.visitors for m in analysis.variant_metrics]

    fig, ax = plt.subplots(figsize=(7.4, 3.9))
    fig.patch.set_facecolor("#ffffff")
    ax.set_facecolor("#ffffff")
    colors = ["#001a4d" if v == "Control" else "#f77e08" for v in variants]
    bars = ax.bar(variants, rates, color=colors, width=0.55)
    ax.set_ylabel("Conversion rate (%)")
    ax.set_title("Primary metric by variant")
    _style_axes(ax)
    for bar, rate in zip(bars, rates):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 0.05,
            f"{rate:.2f}%",
            ha="center",
            va="bottom",
            fontsize=9,
            color="#2b2f38",
        )
    images["conversion_rate"] = _fig_to_b64(fig)

    if analysis.comparisons:
        fig, ax = plt.subplots(figsize=(7.4, 3.7))
        fig.patch.set_facecolor("#ffffff")
        ax.set_facecolor("#ffffff")
        labels = [c.variant for c in analysis.comparisons]
        lifts = [c.relative_lift * 100 for c in analysis.comparisons]
        colors = ["#f77e08" if x > 0 else "#d64545" for x in lifts]
        ax.barh(labels, lifts, color=colors, height=0.45)
        ax.axvline(0, color="#94a3b8", linewidth=0.9)
        ax.set_xlabel("Relative lift vs Control (%)")
        ax.set_title("Lift vs Control")
        _style_axes(ax)
        images["lift"] = _fig_to_b64(fig)

    devices = sorted({d["device"] for d in analysis.device_breakdown})
    if len(devices) > 1 and devices != ["All"]:
        fig, ax = plt.subplots(figsize=(7.6, 3.9))
        fig.patch.set_facecolor("#ffffff")
        ax.set_facecolor("#ffffff")
        x = range(len(variants))
        width = 0.8 / max(len(devices), 1)
        palette = ["#001a4d", "#f77e08", "#0a2a6b", "#ffb45c"]
        for i, device in enumerate(devices):
            vals = []
            for v in variants:
                match = next(
                    (
                        r["conversion_rate"] * 100
                        for r in analysis.device_breakdown
                        if r["variant"] == v and r["device"] == device
                    ),
                    0.0,
                )
                vals.append(match)
            positions = [p + i * width for p in x]
            ax.bar(positions, vals, width=width, label=device, color=palette[i % len(palette)])
        ax.set_xticks([p + width * (len(devices) - 1) / 2 for p in x])
        ax.set_xticklabels(variants)
        ax.set_ylabel("Conversion rate (%)")
        ax.set_title("Conversion rate by device")
        ax.legend(frameon=False, fontsize=8)
        _style_axes(ax)
        images["device"] = _fig_to_b64(fig)

    fig, ax = plt.subplots(figsize=(7.4, 3.3))
    fig.patch.set_facecolor("#ffffff")
    ax.set_facecolor("#ffffff")
    ax.bar(variants, visitors, color="#0a2a6b", width=0.55)
    ax.set_ylabel("Visitors")
    ax.set_title("Sample size by variant")
    _style_axes(ax)
    images["sample_size"] = _fig_to_b64(fig)

    return ChartBundle(images=images, takeaways=build_chart_takeaways(analysis))


def charts_as_data_uris(charts: dict[str, str]) -> dict[str, str]:
    return {k: f"data:image/png;base64,{v}" for k, v in charts.items()}
