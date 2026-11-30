"""Post-generation AI response validator and immutable audit logger."""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from typing import Any

from app_core.config import get_config

REQUIRED_INSIGHT_KEYS = (
    "performance_summary",
    "positive_developments",
    "areas_of_concern",
    "anomaly_detection",
    "possible_explanations",
    "business_impact",
    "recommended_actions",
    "supporting_evidence",
)

PROHIBITED_PHRASES = (
    "definitely caused by",
    "proves fraud",
    "fraudulent activity",
    "100% caused by",
)


def validate_insight_payload(
    insight: dict[str, Any],
    context_payload: dict[str, Any],
    mode: str,
) -> dict[str, Any]:
    """Validate structure, ensure all 8 sections exist, flag unsupported causal/fraud wording, and log audit."""
    cleaned: dict[str, str] = {}
    warnings: list[str] = []

    for key in REQUIRED_INSIGHT_KEYS:
        val = insight.get(key)
        if not val or not isinstance(val, str):
            cleaned[key] = "Insufficient structured evidence returned for this section."
            warnings.append(f"Missing or empty section: {key}")
        else:
            text = val.strip()
            for phrase in PROHIBITED_PHRASES:
                if phrase in text.lower():
                    warnings.append(f"Flagged unsupported assertion '{phrase}' in {key}; softened.")
                    text = re.sub(phrase, "coincides with (requires verification)", text, flags=re.IGNORECASE)
            cleaned[key] = text

    # Collect source table lineage from context KPIs
    source_tables: set[str] = set()
    for k in context_payload.get("kpis", context_payload.get("enterprise_kpis", [])):
        for tbl in k.get("source_tables", []):
            source_tables.add(tbl)

    record = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "domain": context_payload.get("domain", "Unknown"),
        "layer": context_payload.get("layer", "Unknown"),
        "mode": mode,
        "reporting_window": context_payload.get("reporting_window", ""),
        "active_filters": context_payload.get("active_filters", ""),
        "source_tables": sorted(source_tables),
        "validation_warnings": warnings,
        "insight": cleaned,
    }
    _append_audit_log(record)

    return {
        **cleaned,
        "_meta": {
            "mode": mode,
            "timestamp_utc": record["timestamp_utc"],
            "reporting_window": record["reporting_window"],
            "active_filters": record["active_filters"],
            "source_tables": record["source_tables"],
            "validation_warnings": warnings,
        },
    }


def _append_audit_log(record: dict[str, Any]) -> None:
    """Persist audit trail for generated insights without breaking UI on I/O errors."""
    try:
        log_path = get_config().audit_log_path
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with log_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, default=str) + "\n")
    except Exception:
        pass
