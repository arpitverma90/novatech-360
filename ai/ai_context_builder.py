"""Stage A structured analytical context builder for Domain, Cross-Functional, and Executive AI layers."""

from __future__ import annotations

from typing import Any
import pandas as pd

from app_core.filters import GlobalFilters
from analytics.kpi_utils import KPIResult


def _serialize_kpis(kpis: list[KPIResult]) -> list[dict[str, Any]]:
    out = []
    for k in kpis:
        out.append(
            {
                "key": k.key,
                "label": k.label,
                "value": round(float(k.value), 4),
                "formatted": k.formatted,
                "prior_value": None if k.prior_value is None else round(float(k.prior_value), 4),
                "delta_pct": None if k.delta_pct is None else round(float(k.delta_pct), 2),
                "unit": k.unit,
                "status": k.status,
                "source_tables": list(k.source_tables),
            }
        )
    return out


def _df_to_compact_records(df: pd.DataFrame | None, max_rows: int = 10) -> list[dict[str, Any]]:
    if df is None or df.empty:
        return []
    sub = df.head(max_rows).copy()
    for col in sub.columns:
        if pd.api.types.is_float_dtype(sub[col]):
            sub[col] = sub[col].round(3)
        else:
            sub[col] = sub[col].astype(str) if "date" in str(col) or "period" in str(col) else sub[col]
    return sub.to_dict(orient="records")


def build_domain_context(
    domain: str,
    analyst_role: str,
    filters: GlobalFilters,
    data: dict[str, Any],
    anomalies: list[dict[str, Any]],
) -> dict[str, Any]:
    """Build compact, validated Stage A analytical context for Layer 1 Domain Analysts."""
    kpis = _serialize_kpis(data.get("kpis", []))
    highlights: dict[str, Any] = {}

    for key, val in data.items():
        if key in ("kpis", "anomalies") or key.endswith("_page") or key.endswith("_total"):
            continue
        if isinstance(val, pd.DataFrame):
            highlights[key] = _df_to_compact_records(val, max_rows=10)
        elif isinstance(val, dict):
            highlights[key] = {
                k: (_df_to_compact_records(v, 8) if isinstance(v, pd.DataFrame) else v)
                for k, v in val.items()
            }

    return {
        "layer": "Layer 1 - Domain Analyst",
        "domain": domain,
        "analyst_role": analyst_role,
        "reporting_window": f"{filters.start_date.isoformat()} to {filters.end_date.isoformat()}",
        "active_filters": filters.to_label(),
        "comparison_mode": filters.comparison_mode,
        "kpis": kpis,
        "detected_anomalies": anomalies[:8],
        "domain_summaries": highlights,
    }


def build_cross_functional_context(
    filters: GlobalFilters,
    cf_data: dict[str, Any],
    cross_patterns: list[dict[str, Any]],
) -> dict[str, Any]:
    """Build structured Stage A context for Layer 2 Cross-Functional AI Analyst."""
    return {
        "layer": "Layer 2 - Cross-Functional Analyst",
        "domain": "Cross-Functional Intelligence",
        "analyst_role": "Cross-Functional Process Intelligence Analyst",
        "reporting_window": f"{filters.start_date.isoformat()} to {filters.end_date.isoformat()}",
        "active_filters": filters.to_label(),
        "workflows": {
            "procure_to_pay": {
                "po_spend_usd": round(cf_data["p2p"]["po_spend"], 2),
                "gr_reject_pct": round(cf_data["p2p"]["gr_reject_pct"], 3),
                "ap_open_usd": round(cf_data["p2p"]["ap_open"], 2),
                "late_receipt_lines": cf_data["p2p"]["late_lines"],
                "stages": _df_to_compact_records(cf_data["p2p"]["stages"], 6),
            },
            "plan_to_produce": cf_data["p2m"],
            "order_to_cash": {
                "unbilled_units": round(cf_data["o2c"]["unbilled_units"], 1),
                "unbilled_pct": round(cf_data["o2c"]["unbilled_pct"], 2),
                "ar_open_usd": round(cf_data["o2c"]["ar_open"], 2),
                "collection_pct": round(cf_data["o2c"]["collection_pct"], 2),
                "stages": _df_to_compact_records(cf_data["o2c"]["stages"], 5),
            },
            "quality_to_profitability": {
                "total_copq_usd": round(cf_data["q2p"]["total_copq"], 2),
                "copq_pct_revenue": round(cf_data["q2p"]["copq_pct_revenue"], 3),
                "breakdown": _df_to_compact_records(cf_data["q2p"]["breakdown"], 6),
            },
            "inventory_to_working_capital": cf_data["i2wc"],
            "workforce_to_production_top_outliers": _df_to_compact_records(cf_data["w2p"], 10),
        },
        "statistical_correlations": _df_to_compact_records(cf_data["correlations"], 10),
        "cross_domain_patterns": cross_patterns,
    }


def build_executive_advisor_context(
    filters: GlobalFilters,
    exec_data: dict[str, Any],
    cf_data: dict[str, Any],
    cross_patterns: list[dict[str, Any]],
) -> dict[str, Any]:
    """Consolidate enterprise-wide KPIs and cross-functional findings for Layer 3 Executive AI Advisor."""
    return {
        "layer": "Layer 3 - Executive AI Advisor",
        "domain": "Executive Overview",
        "analyst_role": "Management Intelligence Advisor",
        "reporting_window": f"{filters.start_date.isoformat()} to {filters.end_date.isoformat()}",
        "active_filters": filters.to_label(),
        "enterprise_kpis": _serialize_kpis(exec_data.get("kpis", [])),
        "executive_extra": exec_data.get("extra", {}),
        "top_entities": _df_to_compact_records(exec_data.get("entity_summary"), 12),
        "cross_functional_highlights": {
            "unbilled_shipment_pct": round(cf_data["o2c"]["unbilled_pct"], 2),
            "unbilled_units": round(cf_data["o2c"]["unbilled_units"], 1),
            "total_copq_usd": round(cf_data["q2p"]["total_copq"], 2),
            "copq_pct_revenue": round(cf_data["q2p"]["copq_pct_revenue"], 3),
            "ccc_days": round(cf_data["i2wc"]["ccc_days"], 2),
            "dio_days": round(cf_data["i2wc"]["dio_days"], 2),
            "ar_settlement_days": round(cf_data["i2wc"]["ar_settlement_days"], 2),
            "ap_settlement_days": round(cf_data["i2wc"]["ap_settlement_days"], 2),
            "run_time_variance_pct": round(cf_data["p2m"]["run_var_pct"], 2),
            "bom_consumption_variance_pct": round(cf_data["p2m"]["cons_variance_pct"], 2),
        },
        "detected_anomalies": exec_data.get("anomalies", [])[:6],
        "cross_domain_patterns": cross_patterns,
        "correlations": _df_to_compact_records(cf_data["correlations"], 8),
    }
