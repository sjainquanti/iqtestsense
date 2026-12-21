from __future__ import annotations

import io
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pandas as pd

EXCEL_EPOCH = pd.Timestamp("1899-12-30")

VARIANT_ALIASES = {
    "control": "Control",
    "a": "Control",
    "variant a": "Control",
    "variant_a": "Control",
    "b": "Variant B",
    "variant b": "Variant B",
    "variant_b": "Variant B",
    "var b": "Variant B",
    "c": "Variant C",
    "variant c": "Variant C",
    "variant_c": "Variant C",
    "var c": "Variant C",
}

DAILY_REQUIRED = ["test_id", "variant", "visitors", "conversions"]
DAILY_OPTIONAL = [
    "date",
    "device",
    "add_to_cart",
    "revenue_usd",
    "bounces",
    "total_session_seconds",
]

COLUMN_ALIASES = {
    "test_id": ["test_id", "testid", "experiment_id", "exp_id", "test id"],
    "date": ["date", "day", "dt"],
    "variant": ["variant", "variation", "arm", "treatment"],
    "device": ["device", "platform", "device_type"],
    "visitors": ["visitors", "users", "sessions", "traffic", "unique_visitors"],
    "add_to_cart": ["add_to_cart", "atc", "add to cart", "addtocart"],
    "conversions": ["conversions", "convert", "goals", "signups", "purchases"],
    "revenue_usd": ["revenue_usd", "revenue", "rev", "sales", "revenue_usd"],
    "bounces": ["bounces", "bounce"],
    "total_session_seconds": [
        "total_session_seconds",
        "session_seconds",
        "total_time",
        "session_time",
    ],
}


@dataclass
class Brief:
    test_id: str
    test_name: str = ""
    objective: str = ""
    hypothesis: str = ""
    audience: str = ""
    test_type: str = ""
    variants: str = ""
    planned_split: str = ""
    start_date: str | None = None
    end_date: str | None = None
    primary_metric: str = "Conversion rate"
    secondary_metrics: str = ""
    confidence_level: float = 0.95
    notes: str = ""
    free_text: str = ""


@dataclass
class IngestResult:
    brief: Brief
    daily: pd.DataFrame
    available_tests: list[str] = field(default_factory=list)
    raw_variant_map: dict[str, str] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)


def _norm_col(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", str(name).strip().lower()).strip("_")


def _rename_columns(df: pd.DataFrame) -> pd.DataFrame:
    mapping: dict[str, str] = {}
    norms = {_norm_col(c): c for c in df.columns}
    for canonical, aliases in COLUMN_ALIASES.items():
        for alias in aliases:
            key = _norm_col(alias)
            if key in norms:
                mapping[norms[key]] = canonical
                break
    return df.rename(columns=mapping)


def _excel_serial_to_date(value: Any) -> str | None:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    if isinstance(value, pd.Timestamp):
        return value.strftime("%Y-%m-%d")
    if isinstance(value, str):
        value = value.strip()
        if not value:
            return None
        try:
            return pd.to_datetime(value).strftime("%Y-%m-%d")
        except Exception:
            return value
    try:
        num = float(value)
        if 20000 < num < 80000:
            return (EXCEL_EPOCH + pd.Timedelta(days=num)).strftime("%Y-%m-%d")
        return pd.to_datetime(value).strftime("%Y-%m-%d")
    except Exception:
        return str(value)


def canonicalize_variant(label: Any) -> str:
    raw = str(label).strip()
    key = raw.lower().replace("-", " ").replace("_", " ")
    key = re.sub(r"\s+", " ", key)
    compact = key.replace(" ", "")
    if key in VARIANT_ALIASES:
        return VARIANT_ALIASES[key]
    if compact in {"b", "variantb", "varb"}:
        return "Variant B"
    if compact in {"c", "variantc", "varc"}:
        return "Variant C"
    if compact in {"control", "a", "varianta"}:
        return "Control"
    # Title-case unknown labels but keep readable
    if raw.lower().startswith("variant"):
        return " ".join(part.capitalize() for part in raw.replace("_", " ").split())
    return raw


def _parse_confidence(value: Any) -> float:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return 0.95
    text = str(value).strip().replace("%", "")
    try:
        num = float(text)
        return num / 100.0 if num > 1 else num
    except Exception:
        return 0.95


def _brief_from_row(row: pd.Series, free_text: str = "") -> Brief:
    return Brief(
        test_id=str(row.get("test_id", "")).strip(),
        test_name=str(row.get("test_name", "") or "").strip(),
        objective=str(row.get("objective", "") or "").strip(),
        hypothesis=str(row.get("hypothesis", "") or "").strip(),
        audience=str(row.get("audience", "") or "").strip(),
        test_type=str(row.get("test_type", "") or "").strip(),
        variants=str(row.get("variants", "") or "").strip(),
        planned_split=str(row.get("planned_split", "") or "").strip(),
        start_date=_excel_serial_to_date(row.get("start_date")),
        end_date=_excel_serial_to_date(row.get("end_date")),
        primary_metric=str(row.get("primary_metric", "Conversion rate") or "Conversion rate").strip(),
        secondary_metrics=str(row.get("secondary_metrics", "") or "").strip(),
        confidence_level=_parse_confidence(row.get("confidence_level")),
        notes=str(row.get("notes", "") or "").strip(),
        free_text=free_text.strip(),
    )


def _brief_from_text(test_id: str, free_text: str) -> Brief:
    return Brief(test_id=test_id or "UNKNOWN", free_text=free_text.strip(), test_name=test_id or "Uploaded test")


def _prepare_daily(df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, str], list[str]]:
    daily = _rename_columns(df.copy())
    warnings: list[str] = []
    missing = [c for c in DAILY_REQUIRED if c not in daily.columns]
    if missing:
        # allow missing test_id if single experiment
        if missing == ["test_id"]:
            daily["test_id"] = "EXP-UPLOADED"
        else:
            raise ValueError(f"Daily data missing required columns: {missing}")

    for col in DAILY_OPTIONAL:
        if col not in daily.columns:
            daily[col] = pd.NA

    raw_map: dict[str, str] = {}
    canon = []
    for raw in daily["variant"].astype(str):
        mapped = canonicalize_variant(raw)
        raw_map[raw] = mapped
        canon.append(mapped)
    daily["variant_raw"] = daily["variant"].astype(str)
    daily["variant"] = canon

    if "date" in daily.columns:
        daily["date"] = daily["date"].map(_excel_serial_to_date)

    for col in ["visitors", "conversions", "add_to_cart", "revenue_usd", "bounces", "total_session_seconds"]:
        daily[col] = pd.to_numeric(daily[col], errors="coerce")

    if daily["device"].isna().all() or (daily["device"].astype(str).str.strip() == "").all():
        daily["device"] = "All"

    return daily, raw_map, warnings


def _read_tabular(path: Path | None, content: bytes | None, filename: str) -> dict[str, pd.DataFrame]:
    name = filename.lower()
    if name.endswith(".csv"):
        raw = content if content is not None else path.read_bytes()
        df = pd.read_csv(io.BytesIO(raw))
        return {"Daily_Data": df}
    raw = content if content is not None else path.read_bytes()
    xl = pd.ExcelFile(io.BytesIO(raw))
    sheets = {s: xl.parse(s) for s in xl.sheet_names}
    return sheets


def ingest_upload(
    filename: str,
    content: bytes,
    brief_text: str = "",
    test_id: str | None = None,
) -> IngestResult:
    sheets = _read_tabular(None, content, filename)
    sheet_lookup = { _norm_col(k): k for k in sheets }

    briefs_df = None
    daily_df = None

    for key in ("test_briefs", "briefs", "experiments", "metadata"):
        if key in sheet_lookup:
            briefs_df = sheets[sheet_lookup[key]]
            break
    for key in ("daily_data", "daily", "results", "performance", "data"):
        if key in sheet_lookup:
            daily_df = sheets[sheet_lookup[key]]
            break

    if daily_df is None:
        # pick the largest sheet that looks like daily data
        candidates = []
        for name, df in sheets.items():
            renamed = _rename_columns(df)
            score = sum(1 for c in ["variant", "visitors", "conversions"] if c in renamed.columns)
            candidates.append((score, len(df), name, renamed))
        candidates.sort(reverse=True)
        if not candidates or candidates[0][0] < 2:
            raise ValueError("Could not find daily performance data in the upload.")
        daily_df = sheets[candidates[0][2]]

    if briefs_df is None:
        for name, df in sheets.items():
            renamed = _rename_columns(df)
            if "test_name" in renamed.columns or "hypothesis" in renamed.columns:
                briefs_df = df
                break

    daily, raw_map, warnings = _prepare_daily(daily_df)
    available = sorted(daily["test_id"].astype(str).unique().tolist())

    selected = test_id
    if not selected:
        selected = available[0] if len(available) == 1 else None
        if selected is None and briefs_df is not None:
            bdf = _rename_columns(briefs_df)
            if "test_id" in bdf.columns and len(bdf):
                selected = str(bdf.iloc[0]["test_id"])
        if selected is None:
            selected = available[0]

    selected = str(selected)
    if selected not in available:
        raise ValueError(f"test_id '{selected}' not found. Available: {', '.join(available)}")

    daily = daily[daily["test_id"].astype(str) == selected].copy()

    brief = _brief_from_text(selected, brief_text)
    if briefs_df is not None:
        bdf = _rename_columns(briefs_df)
        if "test_id" in bdf.columns:
            match = bdf[bdf["test_id"].astype(str) == selected]
            if not match.empty:
                brief = _brief_from_row(match.iloc[0], free_text=brief_text)
        elif len(bdf) == 1:
            row = bdf.iloc[0].copy()
            row["test_id"] = selected
            brief = _brief_from_row(row, free_text=brief_text)

    if not brief.start_date and daily["date"].notna().any():
        brief.start_date = str(daily["date"].dropna().min())
    if not brief.end_date and daily["date"].notna().any():
        brief.end_date = str(daily["date"].dropna().max())

    return IngestResult(
        brief=brief,
        daily=daily,
        available_tests=available,
        raw_variant_map=raw_map,
        warnings=warnings,
    )


def list_tests_in_upload(filename: str, content: bytes) -> list[str]:
    return [t["id"] for t in summarize_upload(filename, content)["tests"]]


def summarize_upload(filename: str, content: bytes) -> dict[str, Any]:
    """Return experiment ids with friendly names when briefs are present."""
    sheets = _read_tabular(None, content, filename)
    names: dict[str, str] = {}
    ids: list[str] = []

    for _name, df in sheets.items():
        renamed = _rename_columns(df)
        if "test_id" in renamed.columns and "test_name" in renamed.columns:
            for _, row in renamed.iterrows():
                tid = str(row["test_id"]).strip()
                tname = str(row.get("test_name") or "").strip()
                if tid:
                    names[tid] = tname or tid
        if "test_id" in renamed.columns and "variant" in renamed.columns:
            ids = sorted({str(x) for x in renamed["test_id"].astype(str).unique().tolist()})

    if not ids and names:
        ids = sorted(names.keys())

    tests = [{"id": tid, "name": names.get(tid, tid)} for tid in ids]
    return {"filename": filename, "tests": tests}
