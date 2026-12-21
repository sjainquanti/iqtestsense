from __future__ import annotations

from pathlib import Path

import pytest

from backend.app.services.ingest import ingest_upload
from backend.app.services.quality import assess_quality
from backend.app.services.stats import analyze, two_proportion_ztest

SAMPLE = Path(__file__).resolve().parents[2] / "samples" / "AI Hackathon 2026 Raw Test Data 1.xlsx"


@pytest.mark.skipif(not SAMPLE.exists(), reason="sample workbook missing")
def test_exp001_significant_positive_lift():
    content = SAMPLE.read_bytes()
    ingested = ingest_upload(SAMPLE.name, content, test_id="EXP-001")
    quality = assess_quality(ingested.daily, ingested.brief, ingested.raw_variant_map)
    result = analyze(ingested.daily, ingested.brief, quality)

    by_name = {m.variant: m for m in result.variant_metrics}
    assert "Control" in by_name and "Variant B" in by_name
    control = by_name["Control"]
    variant = by_name["Variant B"]
    assert variant.conversion_rate > control.conversion_rate

    comp = result.comparisons[0]
    assert comp.variant == "Variant B"
    assert comp.significant is True
    assert comp.direction == "win"
    assert result.recommendation == "implement"

    # Reproducibility of z-test helper
    z, p = two_proportion_ztest(
        control.conversions, control.visitors, variant.conversions, variant.visitors
    )
    assert abs(z - comp.z_stat) < 1e-9
    assert abs(p - comp.p_value) < 1e-9


@pytest.mark.skipif(not SAMPLE.exists(), reason="sample workbook missing")
def test_exp003_significant_negative_lift():
    content = SAMPLE.read_bytes()
    ingested = ingest_upload(SAMPLE.name, content, test_id="EXP-003")
    quality = assess_quality(ingested.daily, ingested.brief, ingested.raw_variant_map)
    result = analyze(ingested.daily, ingested.brief, quality)
    assert result.comparisons[0].direction == "lose"
    assert result.recommendation == "iterate"
