"""Export deterministic Stage-A analytics and 8-part AI insights from PostgreSQL to static JSON snapshots for GitHub Pages and Vercel."""

from __future__ import annotations

import json
import math
import os
import sys
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

os.environ.setdefault("DISABLE_SQLALCHEMY_CEXT", "1")

import numpy as np
import pandas as pd

from ai.ai_anomaly_detector import detect_cross_domain_patterns
from ai.ai_context_builder import (
    build_cross_functional_context,
    build_domain_context,
    build_executive_advisor_context,
)
from ai.ai_insights_generator import generate_domain_or_enterprise_insight
from analytics.cross_functional import get_cross_functional_data
from analytics.exec_org_prod import (
    get_executive_data,
    get_organisation_data,
    get_product_data,
)
from analytics.filter_options import load_filter_options
from analytics.kpi_utils import KPIResult
from analytics.mfg_qual import get_manufacturing_data, get_quality_data
from analytics.proc_inv import get_inventory_data, get_procurement_data
from analytics.sales_fin import get_finance_data, get_sales_data
from app_core.filters import GlobalFilters

DATA_DIR = ROOT_DIR / "data"

PRESETS = [
    {
        "id": "full",
        "label": "All Years (2022–2026)",
        "start_date": date(2022, 1, 1),
        "end_date": date(2026, 12, 31),
        "granularity": "Quarter",
        "comparison_mode": "None",
    },
    {
        "id": "2026",
        "label": "FY 2026 (vs 2025)",
        "start_date": date(2026, 1, 1),
        "end_date": date(2026, 12, 31),
        "granularity": "Month",
        "comparison_mode": "Prior Year",
    },
    {
        "id": "2025",
        "label": "FY 2025 (vs 2024)",
        "start_date": date(2025, 1, 1),
        "end_date": date(2025, 12, 31),
        "granularity": "Month",
        "comparison_mode": "Prior Year",
    },
    {
        "id": "2024",
        "label": "FY 2024 (vs 2023)",
        "start_date": date(2024, 1, 1),
        "end_date": date(2024, 12, 31),
        "granularity": "Month",
        "comparison_mode": "Prior Year",
    },
    {
        "id": "2023",
        "label": "FY 2023 (vs 2022)",
        "start_date": date(2023, 1, 1),
        "end_date": date(2023, 12, 31),
        "granularity": "Month",
        "comparison_mode": "Prior Year",
    },
    {
        "id": "2022",
        "label": "FY 2022",
        "start_date": date(2022, 1, 1),
        "end_date": date(2022, 12, 31),
        "granularity": "Month",
        "comparison_mode": "None",
    },
]


def _to_json_safe(obj: Any) -> Any:
    """Recursively convert DataFrames, KPIResults, dates, Decimals, and NumPy scalars into JSON-serializable objects."""
    if obj is None:
        return None
    if isinstance(obj, KPIResult):
        return {
            "key": obj.key,
            "label": obj.label,
            "value": round(float(obj.value), 4),
            "formatted": obj.formatted,
            "prior_value": None if obj.prior_value is None else round(float(obj.prior_value), 4),
            "delta_pct": None if obj.delta_pct is None else round(float(obj.delta_pct), 2),
            "unit": obj.unit,
            "higher_is_better": obj.higher_is_better,
            "status": obj.status,
            "source_tables": list(obj.source_tables),
        }
    if isinstance(obj, pd.DataFrame):
        if obj.empty:
            return []
        return [_to_json_safe(rec) for rec in obj.to_dict(orient="records")]
    if isinstance(obj, dict):
        return {str(k): _to_json_safe(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_to_json_safe(v) for v in obj]
    if isinstance(obj, (date, datetime, pd.Timestamp)):
        return obj.isoformat()[:10] if isinstance(obj, date) and not isinstance(obj, datetime) else obj.isoformat()
    if isinstance(obj, Decimal):
        return float(obj)
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.floating, float)):
        val = float(obj)
        if math.isnan(val) or math.isinf(val):
            return None
        return val
    if isinstance(obj, (np.bool_, bool)):
        return bool(obj)
    try:
        if pd.isna(obj):
            return None
    except (TypeError, ValueError):
        pass
    return obj


def _attach_domain_insight(
    domain: str,
    analyst_role: str,
    filters: GlobalFilters,
    data: dict[str, Any],
) -> dict[str, Any]:
    ctx = build_domain_context(domain, analyst_role, filters, data, data.get("anomalies", []))
    insight = generate_domain_or_enterprise_insight(ctx, use_llm=False)
    payload = _to_json_safe(data)
    payload["insight"] = _to_json_safe(insight)
    payload["context"] = _to_json_safe(
        {
            "analyst_role": ctx.get("analyst_role"),
            "layer": ctx.get("layer"),
            "kpis": ctx.get("kpis", []),
            "detected_anomalies": ctx.get("detected_anomalies", []),
            "reporting_window": ctx.get("reporting_window"),
            "active_filters": ctx.get("active_filters"),
        }
    )
    return payload


def export_all() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    opts = load_filter_options()
    bounds = opts["date_bounds"].iloc[0]

    meta = {
        "company": "Novatech Global Industries",
        "platform": "NOVATECH 360",
        "tagline": "Connecting Business Functions. Uncovering Insights. Enabling Smarter Decisions.",
        "generated_utc": datetime.now(UTC).isoformat(timespec="seconds").replace("+00:00", "Z"),
        "date_bounds": {
            "min_date": str(bounds["min_date"])[:10],
            "max_date": str(bounds["max_date"])[:10],
        },
        "entities": _to_json_safe(opts["entities"]),
        "plants": _to_json_safe(opts["plants"]),
        "categories": _to_json_safe(opts["categories"]),
        "presets": [
            {
                "id": p["id"],
                "label": p["label"],
                "start_date": p["start_date"].isoformat(),
                "end_date": p["end_date"].isoformat(),
                "granularity": p["granularity"],
                "comparison_mode": p["comparison_mode"],
            }
            for p in PRESETS
        ],
    }
    (DATA_DIR / "meta.json").write_text(json.dumps(meta, separators=(",", ":")), encoding="utf-8")

    for preset in PRESETS:
        filters = GlobalFilters(
            start_date=preset["start_date"],
            end_date=preset["end_date"],
            granularity=preset["granularity"],
            comparison_mode=preset["comparison_mode"],
        )

        exec_data = get_executive_data(filters)
        cf_data = get_cross_functional_data(filters)
        patterns = detect_cross_domain_patterns(cf_data)

        exec_ctx = build_executive_advisor_context(filters, exec_data, cf_data, patterns)
        exec_insight = generate_domain_or_enterprise_insight(exec_ctx, use_llm=False)
        exec_payload = _to_json_safe(exec_data)
        exec_payload["patterns"] = _to_json_safe(patterns)
        exec_payload["insight"] = _to_json_safe(exec_insight)
        exec_payload["context"] = _to_json_safe(
            {
                "analyst_role": exec_ctx.get("analyst_role"),
                "layer": exec_ctx.get("layer"),
                "enterprise_kpis": exec_ctx.get("enterprise_kpis", []),
                "detected_anomalies": exec_ctx.get("detected_anomalies", []),
                "cross_domain_patterns": patterns,
                "reporting_window": exec_ctx.get("reporting_window"),
                "active_filters": exec_ctx.get("active_filters"),
            }
        )

        cf_ctx = build_cross_functional_context(filters, cf_data, patterns)
        cf_insight = generate_domain_or_enterprise_insight(cf_ctx, use_llm=False)
        cf_payload = _to_json_safe(cf_data)
        cf_payload["patterns"] = _to_json_safe(patterns)
        cf_payload["insight"] = _to_json_safe(cf_insight)
        cf_payload["context"] = _to_json_safe(
            {
                "analyst_role": cf_ctx.get("analyst_role"),
                "layer": cf_ctx.get("layer"),
                "cross_domain_patterns": patterns,
                "statistical_correlations": cf_ctx.get("statistical_correlations", []),
                "reporting_window": cf_ctx.get("reporting_window"),
                "active_filters": cf_ctx.get("active_filters"),
            }
        )

        snapshot = {
            "preset_id": preset["id"],
            "label": preset["label"],
            "filters_label": filters.to_label(),
            "executive": exec_payload,
            "organisation": _attach_domain_insight(
                "Organisation",
                "Workforce Intelligence Analyst",
                filters,
                get_organisation_data(filters, roster_page=1, page_size=100),
            ),
            "product": _attach_domain_insight(
                "Product",
                "Product Intelligence Analyst",
                filters,
                get_product_data(filters, sku_page=1, page_size=100),
            ),
            "procurement": _attach_domain_insight(
                "Procurement",
                "Procurement Intelligence Analyst",
                filters,
                get_procurement_data(filters, po_page=1, page_size=100),
            ),
            "inventory": _attach_domain_insight(
                "Inventory",
                "Inventory Intelligence Analyst",
                filters,
                get_inventory_data(filters, bal_page=1, page_size=100),
            ),
            "manufacturing": _attach_domain_insight(
                "Manufacturing",
                "Production Intelligence Analyst",
                filters,
                get_manufacturing_data(filters, order_page=1, page_size=100),
            ),
            "quality": _attach_domain_insight(
                "Quality",
                "Quality Intelligence Analyst",
                filters,
                get_quality_data(filters, nc_page=1, page_size=100),
            ),
            "sales": _attach_domain_insight(
                "Sales",
                "Sales Intelligence Analyst",
                filters,
                get_sales_data(filters, cust_page=1, page_size=100),
            ),
            "finance": _attach_domain_insight(
                "Finance",
                "Financial Intelligence Analyst",
                filters,
                get_finance_data(filters, gl_page=1, page_size=100),
            ),
            "cross_functional": cf_payload,
        }

        out_path = DATA_DIR / f"snapshot_{preset['id']}.json"
        out_path.write_text(json.dumps(snapshot, separators=(",", ":")), encoding="utf-8")
        print(f"Exported {out_path.name} ({out_path.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    export_all()
