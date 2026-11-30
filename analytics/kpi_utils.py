"""KPI formatting, period comparison, statistical anomaly detection, and evidence packaging."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class KPIResult:
    """Validated KPI metric with current, prior, delta, and threshold status."""

    key: str
    label: str
    value: float
    formatted: str
    prior_value: float | None = None
    delta_pct: float | None = None
    unit: str = ""
    higher_is_better: bool = True
    status: str = "neutral"  # good | warn | bad | neutral
    source_tables: tuple[str, ...] = ()


def safe_div(num: float | int | None, den: float | int | None, default: float = 0.0) -> float:
    """Safe floating-point division handling None and zero."""
    if num is None or den is None:
        return default
    den_f = float(den)
    if abs(den_f) < 1e-12:
        return default
    return float(num) / den_f


def pct_delta(curr: float | None, prev: float | None) -> float | None:
    """Compute percentage change between current and prior values."""
    if curr is None or prev is None:
        return None
    prev_f = float(prev)
    if abs(prev_f) < 1e-12:
        return None
    return ((float(curr) - prev_f) / abs(prev_f)) * 100.0


def fmt_currency(val: float | None, decimals: int = 2) -> str:
    """Format USD currency compactly for executive/financial displays."""
    if val is None or (isinstance(val, float) and np.isnan(val)):
        return "$0.00"
    v = float(val)
    sign = "-" if v < 0 else ""
    av = abs(v)
    if av >= 1_000_000_000:
        return f"{sign}${av / 1_000_000_000:,.2f}B"
    if av >= 1_000_000:
        return f"{sign}${av / 1_000_000:,.2f}M"
    if av >= 1_000:
        return f"{sign}${av / 1_000:,.1f}K"
    return f"{sign}${av:,.{decimals}f}"


def fmt_number(val: float | None, decimals: int = 0) -> str:
    """Format numeric quantities compactly."""
    if val is None or (isinstance(val, float) and np.isnan(val)):
        return "0"
    v = float(val)
    av = abs(v)
    if av >= 1_000_000:
        return f"{v / 1_000_000:,.2f}M"
    if av >= 10_000:
        return f"{v / 1_000:,.1f}K"
    return f"{v:,.{decimals}f}"


def fmt_pct(val: float | None, decimals: int = 2) -> str:
    if val is None or (isinstance(val, float) and np.isnan(val)):
        return "0.00%"
    return f"{float(val):,.{decimals}f}%"


def evaluate_kpi(
    key: str,
    label: str,
    value: float,
    formatted: str,
    prior_value: float | None = None,
    unit: str = "",
    higher_is_better: bool = True,
    warn_threshold: float | None = None,
    bad_threshold: float | None = None,
    source_tables: tuple[str, ...] = (),
) -> KPIResult:
    """Build a KPIResult with consistent delta and status evaluation."""
    delta = pct_delta(value, prior_value)
    status = "neutral"
    if bad_threshold is not None and warn_threshold is not None:
        if higher_is_better:
            if value < bad_threshold:
                status = "bad"
            elif value < warn_threshold:
                status = "warn"
            else:
                status = "good"
        else:
            if value > bad_threshold:
                status = "bad"
            elif value > warn_threshold:
                status = "warn"
            else:
                status = "good"
    elif delta is not None:
        if abs(delta) < 0.25:
            status = "neutral"
        elif (delta > 0 and higher_is_better) or (delta < 0 and not higher_is_better):
            status = "good"
        else:
            status = "warn" if abs(delta) < 5.0 else "bad"

    return KPIResult(
        key=key,
        label=label,
        value=float(value),
        formatted=formatted,
        prior_value=None if prior_value is None else float(prior_value),
        delta_pct=delta,
        unit=unit,
        higher_is_better=higher_is_better,
        status=status,
        source_tables=source_tables,
    )


def detect_series_anomalies(
    df: pd.DataFrame,
    entity_col: str,
    metric_col: str,
    label: str,
    z_threshold: float = 2.0,
    min_points: int = 5,
    higher_is_bad: bool = True,
) -> list[dict[str, Any]]:
    """Deterministic Z-score + IQR statistical anomaly detection on cross-sectional or time series."""
    if df is None or df.empty or len(df) < min_points or metric_col not in df.columns:
        return []
    work = df[[entity_col, metric_col]].dropna().copy()
    work[metric_col] = pd.to_numeric(work[metric_col], errors="coerce")
    work = work.dropna()
    if len(work) < min_points:
        return []

    vals = work[metric_col].to_numpy(dtype=float)
    mean = float(np.mean(vals))
    std = float(np.std(vals, ddof=1))
    q1, q3 = float(np.percentile(vals, 25)), float(np.percentile(vals, 75))
    iqr = q3 - q1

    anomalies: list[dict[str, Any]] = []
    if std < 1e-9 and iqr < 1e-9:
        return anomalies

    for _, row in work.iterrows():
        val = float(row[metric_col])
        z = (val - mean) / std if std > 1e-9 else 0.0
        iqr_out = (val > q3 + 1.5 * iqr) or (val < q1 - 1.5 * iqr) if iqr > 1e-9 else False
        if abs(z) >= z_threshold or iqr_out:
            direction = "above" if val > mean else "below"
            severity = "High" if abs(z) >= 2.8 else "Medium"
            if (higher_is_bad and val < mean) or (not higher_is_bad and val > mean):
                severity = "Positive Outlier"
            anomalies.append(
                {
                    "metric": label,
                    "entity": str(row[entity_col]),
                    "value": round(val, 4),
                    "baseline_mean": round(mean, 4),
                    "z_score": round(z, 2),
                    "direction": direction,
                    "severity": severity,
                }
            )
    anomalies.sort(key=lambda x: abs(x["z_score"]), reverse=True)
    return anomalies[:8]
