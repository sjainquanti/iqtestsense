from __future__ import annotations

from pathlib import Path

import pytest

from backend.app.services.ingest import ingest_upload
from backend.app.services.quality import assess_quality
from backend.app.services.stats import analyze

SAMPLE = Path(__file__).resolve().parents[2] / "samples" / "AI Hackathon 2026 Raw Test Data 1.xlsx"


@pytest.mark.skipif(not SAMPLE.exists(), reason="sample workbook missing")
def test_exp004_flags_data_issues():
    content = SAMPLE.read_bytes()
    ingested = ingest_upload(SAMPLE.name, content, test_id="EXP-004")
    quality = assess_quality(ingested.daily, ingested.brief, ingested.raw_variant_map)
    codes = {f.code for f in quality.flags}

    assert "variant_label_aliases" in codes
    assert "duplicate_rows" in codes
    assert "conversions_gt_visitors" in codes
    assert "missing_bounces" in codes
    assert "traffic_split_imbalance" in codes
    assert quality.critical_count >= 1

    result = analyze(ingested.daily, ingested.brief, quality)
    assert result.recommendation == "investigate"
