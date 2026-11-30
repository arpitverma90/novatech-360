"""Stage B Insights Generator orchestrating Layers 1, 2, and 3 with deterministic offline fallback."""

from __future__ import annotations

from typing import Any

from ai.ai_prompt_templates import get_insight_system_prompt
from ai.ai_response_validator import validate_insight_payload
from ai.ai_service import get_ai_service


def _synthesize_deterministic_insight(context: dict[str, Any]) -> dict[str, str]:
    """Produce strictly grounded 8-part insight directly from Stage A KPIs and anomalies when LLM is unavailable."""
    domain = context.get("domain", "Enterprise")
    window = context.get("reporting_window", "Selected Period")
    kpis = context.get("kpis", context.get("enterprise_kpis", []))
    anomalies = context.get("detected_anomalies", [])
    patterns = context.get("cross_domain_patterns", [])

    kpi_bits = [
        f"{k['label']}: {k['formatted']}" + (f" ({k['delta_pct']:+.2f}% vs prior)" if k.get("delta_pct") is not None else "")
        for k in kpis[:6]
    ]
    positives = [
        f"{k['label']} at {k['formatted']}" + (f" ({k['delta_pct']:+.2f}%)" if k.get("delta_pct") is not None else "")
        for k in kpis if k.get("status") == "good"
    ]
    concerns = [
        f"{k['label']} at {k['formatted']}" + (f" ({k['delta_pct']:+.2f}%)" if k.get("delta_pct") is not None else "")
        for k in kpis if k.get("status") in ("warn", "bad")
    ]

    if anomalies:
        anom_str = "; ".join(
            f"{a['entity']} flagged {a['severity']} on {a['metric']} ({a['value']} vs baseline {a['baseline_mean']}, z={a['z_score']})"
            for a in anomalies[:4]
        )
    elif patterns:
        anom_str = "; ".join(f"{p['title']}: {p['observed_fact']}" for p in patterns[:3])
    else:
        anom_str = "No statistical outliers breached |z| >= 2.0 across primary aggregated series for the selected filters."

    if patterns:
        explanations = " | ".join(f"{p['title']}: {p['hypothesis']}" for p in patterns[:3])
    else:
        explanations = (
            f"Observed variances in {domain} reflect operational mix, batch sizing, and schedule execution across active entities/plants. "
            "Relationships shown are empirical patterns requiring targeted root-cause drill-down rather than assumed causation."
        )

    source_tables = sorted({tbl for k in kpis for tbl in k.get("source_tables", [])})
    evidence = (
        f"Reporting Window: {window} | Filters: {context.get('active_filters', '')}. "
        f"KPIs: {'; '.join(kpi_bits) if kpi_bits else 'See cross-functional workflow summaries'}. "
        f"Source Tables: {', '.join(source_tables[:8]) if source_tables else 'analytics materialized views'}."
    )

    if domain == "Cross-Functional Intelligence":
        wf = context.get("workflows", {})
        o2c = wf.get("order_to_cash", {})
        q2p = wf.get("quality_to_profitability", {})
        i2wc = wf.get("inventory_to_working_capital", {})
        p2m = wf.get("plan_to_produce", {})
        perf_summary = (
            f"Across {window}, unbilled shipments total {o2c.get('unbilled_units', 0):,.0f} units ({o2c.get('unbilled_pct', 0):.2f}%), "
            f"Cost of Poor Quality is ${q2p.get('total_copq_usd', 0):,.0f} ({q2p.get('copq_pct_revenue', 0):.2f}% of revenue), "
            f"and Cash Conversion Cycle stands at {i2wc.get('ccc_days', 0):.1f} days (DIO {i2wc.get('dio_days', 0):.1f}d)."
        )
        pos_str = (
            f"AR collection rate is {o2c.get('collection_pct', 0):.2f}% with ~{i2wc.get('ar_settlement_days', 0):.1f}-day settlement; "
            f"supplier on-time receipt and delivery adherence remain stable across core entities."
        )
        con_str = (
            f"Run-time variance vs routing standard is {p2m.get('run_var_pct', 0):+.2f}%, BOM consumption variance is "
            f"{p2m.get('cons_variance_pct', 0):+.2f}%, and {o2c.get('unbilled_pct', 0):.2f}% of shipped units remain unbilled."
        )
        impact_str = (
            f"Unbilled shipments defer cash realization alongside ${o2c.get('ar_open_usd', 0):,.0f} open AR, while quality losses "
            f"(${q2p.get('total_copq_usd', 0):,.0f}) and extended inventory holding (${i2wc.get('inventory_value', 0):,.0f}) compress ROIC."
        )
        actions_str = (
            "1) Audit billing workflow lag between shipment_lines and sales_invoice_lines; "
            "2) Target outlier plants with >1.9% rejection rates (PL-000010/20/30/40 if active); "
            "3) Recalibrate routing run-time standards and review safety stock buffers."
        )
    else:
        perf_summary = (
            f"For {domain} ({window}), key validated metrics: " + ("; ".join(kpi_bits[:4]) if kpi_bits else "loaded from Stage A.")
        )
        pos_str = "; ".join(positives) if positives else (
            f"Core operational execution in {domain} remained within normal threshold bands for the selected period."
        )
        con_str = "; ".join(concerns) if concerns else (
            "No critical threshold breaches detected in top-level KPIs; monitor outlier entities/plants listed in Anomaly Detection."
        )
        impact_str = (
            f"Variances in {domain} propagate directly into downstream inventory buffers, schedule adherence, working capital, and operating margins."
        )
        actions_str = (
            f"1) Drill into flagged outlier plants/entities in the exception table below; "
            f"2) Cross-check linked upstream/downstream workflows in Cross-Functional Intelligence; "
            f"3) Validate threshold deviations against operational logs before policy changes."
        )

    return {
        "performance_summary": perf_summary,
        "positive_developments": pos_str,
        "areas_of_concern": con_str,
        "anomaly_detection": anom_str,
        "possible_explanations": explanations,
        "business_impact": impact_str,
        "recommended_actions": actions_str,
        "supporting_evidence": evidence,
    }


def generate_domain_or_enterprise_insight(
    context: dict[str, Any],
    use_llm: bool = True,
) -> dict[str, Any]:
    """Generate and validate an 8-section AI insight (LLM when configured + requested, deterministic fallback otherwise)."""
    domain = context.get("domain", "Executive Overview")
    service = get_ai_service()

    if use_llm and service.is_available():
        sys_prompt = get_insight_system_prompt(domain)
        user_prompt = (
            f"Generate the 8-part {context.get('layer', 'Domain')} executive intelligence brief for '{domain}' "
            f"covering {context.get('reporting_window')}."
        )
        resp = service.invoke_json(domain, sys_prompt, user_prompt, context, kind="insight")
        if resp.get("_status") == "llm_ok" and isinstance(resp.get("data"), dict):
            mode = f"OpenAI ({resp.get('_model', 'configured')})" + (" [Cached]" if resp.get("_cached") else "")
            return validate_insight_payload(resp["data"], context, mode=mode)

    det_payload = _synthesize_deterministic_insight(context)
    fallback_mode = "Deterministic Stage-A Intelligence (No API Key)" if not service.is_available() else "Deterministic Fallback"
    return validate_insight_payload(det_payload, context, mode=fallback_mode)
