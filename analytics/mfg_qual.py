"""Deterministic analytics for Manufacturing and Quality workspaces."""

from __future__ import annotations

from typing import Any
import pandas as pd

from app_core.db import run_query, run_paginated_query
from app_core.filters import GlobalFilters, build_where_clauses
from analytics.filter_options import mv_where, period_bucket_sql
from analytics.kpi_utils import (
    evaluate_kpi,
    fmt_currency,
    fmt_number,
    fmt_pct,
    safe_div,
    detect_series_anomalies,
)


def _mfg_period_metrics(filters: GlobalFilters, use_prior: bool = False) -> dict[str, float]:
    mw, mp = mv_where(filters, "m", use_prior=use_prior, prefix="mp")
    r = run_query(
        f"""
        SELECT COALESCE(SUM(order_count), 0) AS orders,
               COALESCE(SUM(planned_qty), 0) AS planned_qty,
               COALESCE(SUM(released_qty), 0) AS released_qty,
               COALESCE(SUM(good_qty), 0) AS good_qty,
               COALESCE(SUM(rejected_qty), 0) AS rej_qty,
               COALESCE(SUM(on_time_orders), 0) AS on_time_orders,
               COALESCE(SUM(consumed_cost), 0) AS consumed_cost,
               COALESCE(SUM(actual_run_min), 0) AS actual_run_min,
               COALESCE(SUM(std_run_min), 0) AS std_run_min,
               COALESCE(SUM(scrap_cost), 0) AS scrap_cost,
               COALESCE(SUM(rework_cost), 0) AS rework_cost,
               COALESCE(SUM(total_downtime_min), 0) AS dt_min,
               COALESCE(SUM(unplanned_downtime_min), 0) AS unpl_dt_min
        FROM analytics.mv_manufacturing_monthly m
        WHERE {mw}
        """,
        mp,
    ).iloc[0]
    good = float(r["good_qty"])
    rej = float(r["rej_qty"])
    orders = float(r["orders"])
    std_run = float(r["std_run_min"])
    act_run = float(r["actual_run_min"])
    return {
        "orders": orders,
        "good_qty": good,
        "rejected_qty": rej,
        "yield_pct": safe_div(good, good + rej) * 100.0,
        "schedule_adherence_pct": safe_div(float(r["on_time_orders"]), orders) * 100.0,
        "run_var_pct": safe_div(act_run - std_run, std_run) * 100.0,
        "scrap_rework_cost": float(r["scrap_cost"]) + float(r["rework_cost"]),
        "dt_hours": float(r["dt_min"]) / 60.0,
        "unpl_dt_hours": float(r["unpl_dt_min"]) / 60.0,
        "consumed_cost": float(r["consumed_cost"]),
    }


def get_manufacturing_data(filters: GlobalFilters, order_page: int = 1, page_size: int = 20) -> dict[str, Any]:
    """Manufacturing orders, routing run-time variance, downtime, consumption & plant outliers."""
    curr = _mfg_period_metrics(filters, False)
    prior = _mfg_period_metrics(filters, True) if filters.comparison_mode != "None" else {}

    kpis = [
        evaluate_kpi("mfg_orders", "Production Orders", curr["orders"], fmt_number(curr["orders"]),
                     prior.get("orders"), "Orders", True, source_tables=("manufacturing.production_orders",)),
        evaluate_kpi("good_qty", "Good Output Units", curr["good_qty"], fmt_number(curr["good_qty"]),
                     prior.get("good_qty"), "Units", True, source_tables=("manufacturing.production_outputs",)),
        evaluate_kpi("yield_pct", "Production Yield", curr["yield_pct"], fmt_pct(curr["yield_pct"]),
                     prior.get("yield_pct"), "%", True, warn_threshold=98.5, bad_threshold=97.5,
                     source_tables=("manufacturing.production_outputs",)),
        evaluate_kpi("run_var", "Run-Time Variance vs Std", curr["run_var_pct"], f"{curr['run_var_pct']:+.2f}%",
                     prior.get("run_var_pct"), "%", False, warn_threshold=15.0, bad_threshold=30.0,
                     source_tables=("manufacturing.production_order_operations", "manufacturing.routing_operations")),
        evaluate_kpi("unpl_dt", "Unplanned Downtime", curr["unpl_dt_hours"], f"{curr['unpl_dt_hours']:,.1f} hrs",
                     prior.get("unpl_dt_hours"), "Hours", False, source_tables=("manufacturing.downtime_events",)),
        evaluate_kpi("mat_cost", "Material Consumption Cost", curr["consumed_cost"], fmt_currency(curr["consumed_cost"]),
                     prior.get("consumed_cost"), "USD", False, source_tables=("manufacturing.material_consumption",)),
        evaluate_kpi("sr_cost", "Scrap & Rework Cost", curr["scrap_rework_cost"], fmt_currency(curr["scrap_rework_cost"]),
                     prior.get("scrap_rework_cost"), "USD", False, source_tables=("manufacturing.scrap_rework",)),
    ]

    mw, mp = mv_where(filters, "m", prefix="mt")
    bucket = period_bucket_sql("m.month_start", filters.granularity)
    trend_df = run_query(
        f"""
        SELECT {bucket} AS period,
               SUM(good_qty) AS good_qty,
               SUM(rejected_qty) AS rejected_qty,
               SUM(scrap_cost + rework_cost) AS scrap_rework_cost,
               SUM(unplanned_downtime_min)/60.0 AS unplanned_dt_hours,
               SUM(planned_downtime_min)/60.0 AS planned_dt_hours,
               ROUND(SUM(good_qty)*100.0/NULLIF(SUM(good_qty+rejected_qty),0), 3) AS yield_pct
        FROM analytics.mv_manufacturing_monthly m
        WHERE {mw}
        GROUP BY 1 ORDER BY 1
        """,
        mp,
    )

    plant_df = run_query(
        f"""
        SELECT pl.plant_code, pl.plant_name, pl.plant_type,
               SUM(m.order_count) AS orders,
               SUM(m.good_qty) AS good_qty,
               SUM(m.rejected_qty) AS rejected_qty,
               ROUND(SUM(m.rejected_qty)*100.0/NULLIF(SUM(m.good_qty+m.rejected_qty),0), 3) AS reject_rate_pct,
               ROUND((SUM(m.actual_run_min)-SUM(m.std_run_min))*100.0/NULLIF(SUM(m.std_run_min),0), 2) AS run_var_pct,
               ROUND(SUM(m.unplanned_downtime_min)/60.0, 1) AS unplanned_dt_hours,
               SUM(m.scrap_cost + m.rework_cost) AS scrap_rework_cost
        FROM analytics.mv_manufacturing_monthly m
        JOIN organization.plants pl ON pl.plant_id = m.plant_id
        WHERE {mw}
        GROUP BY 1, 2, 3 ORDER BY reject_rate_pct DESC
        """,
        mp,
    )

    dt_w, dt_p = build_where_clauses(
        filters, date_col="de.downtime_start_at", entity_col="pl.legal_entity_id", plant_col="wc.plant_id", prefix="dt"
    )
    dt_df = run_query(
        f"""
        SELECT de.downtime_category, de.is_planned,
               COUNT(*) AS events,
               ROUND(SUM(de.downtime_minutes)/60.0, 1) AS downtime_hours
        FROM manufacturing.downtime_events de
        JOIN manufacturing.work_centres wc ON wc.work_centre_id = de.work_centre_id
        JOIN organization.plants pl ON pl.plant_id = wc.plant_id
        WHERE {dt_w}
        GROUP BY 1, 2 ORDER BY downtime_hours DESC
        """,
        dt_p,
    )

    po_w, po_p = build_where_clauses(
        filters, date_col="po.actual_start_at", entity_col="pl.legal_entity_id", plant_col="po.plant_id", category_col="pr.category_id", prefix="poe"
    )
    order_base = f"""
        SELECT po.production_order_number, pl.plant_code, pr.product_code, pr.product_name,
               po.actual_start_at::date AS start_date, po.released_quantity,
               COALESCE(o.good_qty, 0) AS good_qty, COALESCE(o.rejected_qty, 0) AS rejected_qty
        FROM manufacturing.production_orders po
        JOIN organization.plants pl ON pl.plant_id = po.plant_id
        JOIN product.products pr ON pr.product_id = po.product_id
        LEFT JOIN (
            SELECT production_order_id, SUM(good_quantity) AS good_qty, SUM(rejected_quantity) AS rejected_qty
            FROM manufacturing.production_outputs GROUP BY 1
        ) o ON o.production_order_id = po.production_order_id
        WHERE {po_w}
    """
    order_df, order_total = run_paginated_query(order_base, "rejected_qty DESC, start_date DESC", po_p, page=order_page, page_size=page_size)

    anomalies = detect_series_anomalies(plant_df, "plant_code", "reject_rate_pct", "Plant Rejection Rate (%)", z_threshold=1.8)
    anomalies += detect_series_anomalies(plant_df, "plant_code", "run_var_pct", "Plant Run-Time Variance (%)", z_threshold=2.0)

    return {
        "kpis": kpis,
        "trend": trend_df,
        "by_plant": plant_df,
        "downtime_breakdown": dt_df,
        "order_page": order_df,
        "order_total": order_total,
        "anomalies": anomalies,
    }


def _qual_period_metrics(filters: GlobalFilters, use_prior: bool = False) -> dict[str, float]:
    qw, qp = mv_where(filters, "q", use_prior=use_prior, prefix="qp")
    qi = run_query(
        f"""
        SELECT COALESCE(SUM(inspection_count), 0) AS total_insp,
               COALESCE(SUM(pass_count), 0) AS pass_cnt,
               COALESCE(SUM(fail_count), 0) AS fail_cnt,
               COALESCE(SUM(sample_size), 0) AS sample_size,
               COALESCE(SUM(rejected_qty), 0) AS rej_qty
        FROM analytics.mv_quality_monthly q
        WHERE {qw}
        """,
        qp,
    ).iloc[0]

    nc_w, nc_p = build_where_clauses(
        filters, date_col="nc.detected_at", entity_col="pl.legal_entity_id", plant_col="nc.plant_id", category_col="pr.category_id", use_prior_period=use_prior, prefix="qnc"
    )
    nc = run_query(
        f"""
        SELECT COUNT(*) AS nc_cnt,
               SUM(CASE WHEN nc.severity='Major' THEN 1 ELSE 0 END) AS major_cnt
        FROM quality.quality_nonconformances nc
        JOIN organization.plants pl ON pl.plant_id = nc.plant_id
        JOIN product.products pr ON pr.product_id = nc.product_id
        WHERE {nc_w}
        """,
        nc_p,
    ).iloc[0]

    cc_w, cc_p = build_where_clauses(
        filters, date_col="cc.reported_at", entity_col="so.legal_entity_id", category_col="pr.category_id", use_prior_period=use_prior, prefix="qcc"
    )
    cc = run_query(
        f"""
        SELECT COUNT(DISTINCT cc.customer_complaint_id) AS comp_cnt,
               COALESCE(SUM(cr.resolution_cost), 0) AS warranty_cost
        FROM quality.customer_complaints cc
        JOIN product.products pr ON pr.product_id = cc.product_id
        LEFT JOIN sales.sales_orders so ON so.sales_order_id = cc.sales_order_id
        LEFT JOIN quality.complaint_resolutions cr ON cr.customer_complaint_id = cc.customer_complaint_id
        WHERE {cc_w}
        """,
        cc_p,
    ).iloc[0]

    insp_cnt = float(qi["total_insp"])
    pass_cnt = float(qi["pass_cnt"])
    sample = float(qi["sample_size"])
    rej = float(qi["rej_qty"])
    return {
        "insp_cnt": insp_cnt,
        "pass_rate": safe_div(pass_cnt, insp_cnt) * 100.0,
        "defect_rate": safe_div(rej, sample) * 100.0,
        "nc_cnt": float(nc["nc_cnt"]),
        "major_nc": float(nc["major_cnt"] or 0),
        "complaints": float(cc["comp_cnt"]),
        "warranty_cost": float(cc["warranty_cost"]),
    }


def get_quality_data(filters: GlobalFilters, nc_page: int = 1, page_size: int = 20) -> dict[str, Any]:
    """Quality assurance, SPC spec compliance, nonconformances, CAPA, complaints, and audits."""
    curr = _qual_period_metrics(filters, False)
    prior = _qual_period_metrics(filters, True) if filters.comparison_mode != "None" else {}

    # Inspection lot spec compliance & CAPA cycle time
    ir_w, ir_p = build_where_clauses(
        filters, date_col="ir.inspected_at", entity_col="pl.legal_entity_id", plant_col="il.plant_id", category_col="pr.category_id", prefix="qir"
    )
    spec_row = run_query(
        f"""
        SELECT COUNT(*) AS res_cnt,
               SUM(CASE WHEN ir.is_within_spec THEN 1 ELSE 0 END) AS in_spec
        FROM quality.inspection_results ir
        JOIN quality.inspection_lots il ON il.inspection_lot_id = ir.inspection_lot_id
        JOIN organization.plants pl ON pl.plant_id = il.plant_id
        JOIN product.products pr ON pr.product_id = il.product_id
        WHERE {ir_w}
        """,
        ir_p,
    ).iloc[0]
    spec_pct = safe_div(float(spec_row["in_spec"] or 0), float(spec_row["res_cnt"] or 0)) * 100.0

    ca_w, ca_p = build_where_clauses(
        filters, date_col="ca.opened_at", entity_col="pl.legal_entity_id", plant_col="nc.plant_id", category_col="pr.category_id", prefix="qca"
    )
    capa_row = run_query(
        f"""
        SELECT COUNT(*) AS capa_cnt,
               ROUND(AVG(EXTRACT(EPOCH FROM (ca.completed_at - ca.opened_at))/86400.0), 2) AS avg_days
        FROM quality.corrective_actions ca
        JOIN quality.quality_nonconformances nc ON nc.nonconformance_id = ca.nonconformance_id
        JOIN organization.plants pl ON pl.plant_id = nc.plant_id
        JOIN product.products pr ON pr.product_id = nc.product_id
        WHERE {ca_w}
        """,
        ca_p,
    ).iloc[0]

    aud_w, aud_p = build_where_clauses(filters, date_col="qa.planned_start_date", entity_col="pl.legal_entity_id", plant_col="qa.plant_id", prefix="qau")
    aud_row = run_query(
        f"""
        SELECT COUNT(*) AS audit_cnt, ROUND(AVG(qa.audit_score), 2) AS avg_score
        FROM quality.quality_audits qa
        LEFT JOIN organization.plants pl ON pl.plant_id = qa.plant_id
        WHERE {aud_w}
        """,
        aud_p,
    ).iloc[0]

    kpis = [
        evaluate_kpi("pass_rate", "Final Inspection Pass Rate", curr["pass_rate"], fmt_pct(curr["pass_rate"]),
                     prior.get("pass_rate"), "%", True, warn_threshold=85.0, bad_threshold=75.0,
                     source_tables=("manufacturing.quality_inspections", "analytics.mv_quality_monthly")),
        evaluate_kpi("spec_pct", "Characteristic In-Spec Rate", spec_pct, fmt_pct(spec_pct),
                     None, "%", True, warn_threshold=95.0, bad_threshold=90.0,
                     source_tables=("quality.inspection_results",)),
        evaluate_kpi("nc_cnt", "Nonconformances (NCs)", curr["nc_cnt"], fmt_number(curr["nc_cnt"]),
                     prior.get("nc_cnt"), "NCs", False, source_tables=("quality.quality_nonconformances",)),
        evaluate_kpi("capa_days", "Avg CAPA Closure Time", float(capa_row["avg_days"] or 0), f"{float(capa_row['avg_days'] or 0):.1f} days",
                     None, "Days", False, source_tables=("quality.corrective_actions",)),
        evaluate_kpi("complaints", "Customer Complaints", curr["complaints"], fmt_number(curr["complaints"]),
                     prior.get("complaints"), "Cases", False, source_tables=("quality.customer_complaints",)),
        evaluate_kpi("warranty_cost", "Complaint Resolution Cost", curr["warranty_cost"], fmt_currency(curr["warranty_cost"]),
                     prior.get("warranty_cost"), "USD", False, source_tables=("quality.complaint_resolutions",)),
        evaluate_kpi("audit_score", "Avg Quality Audit Score", float(aud_row["avg_score"] or 0), f"{float(aud_row['avg_score'] or 0):.1f} / 100",
                     None, "Score", True, source_tables=("quality.quality_audits",)),
    ]

    qw, qp = mv_where(filters, "q", prefix="qt")
    bucket = period_bucket_sql("q.month_start", filters.granularity)
    trend_df = run_query(
        f"""
        SELECT {bucket} AS period,
               SUM(inspection_count) AS inspections,
               SUM(fail_count) AS fail_count,
               ROUND(SUM(pass_count)*100.0/NULLIF(SUM(inspection_count),0), 2) AS pass_rate_pct,
               ROUND(SUM(rejected_qty)*100.0/NULLIF(SUM(sample_size),0), 3) AS sample_defect_pct
        FROM analytics.mv_quality_monthly q
        WHERE {qw}
        GROUP BY 1 ORDER BY 1
        """,
        qp,
    )

    plant_qual = run_query(
        f"""
        SELECT pl.plant_code, pl.plant_name,
               SUM(q.inspection_count) AS inspections,
               SUM(q.fail_count) AS failed_lots,
               ROUND(SUM(q.pass_count)*100.0/NULLIF(SUM(q.inspection_count),0), 2) AS pass_rate_pct,
               ROUND(SUM(q.rejected_qty)*100.0/NULLIF(SUM(q.sample_size),0), 3) AS defect_rate_pct
        FROM analytics.mv_quality_monthly q
        JOIN organization.plants pl ON pl.plant_id = q.plant_id
        WHERE {qw}
        GROUP BY 1, 2 ORDER BY defect_rate_pct DESC
        """,
        qp,
    )

    nc_w, nc_p = build_where_clauses(
        filters, date_col="nc.detected_at", entity_col="pl.legal_entity_id", plant_col="nc.plant_id", category_col="pr.category_id", prefix="ncd"
    )
    disp_df = run_query(
        f"""
        SELECT qd.disposition_type, COUNT(*) AS count,
               SUM(qd.disposition_quantity) AS units,
               SUM(COALESCE(qd.estimated_cost, 0)) AS est_cost_usd
        FROM quality.quality_dispositions qd
        JOIN quality.quality_nonconformances nc ON nc.nonconformance_id = qd.nonconformance_id
        JOIN organization.plants pl ON pl.plant_id = nc.plant_id
        JOIN product.products pr ON pr.product_id = nc.product_id
        WHERE {nc_w}
        GROUP BY 1 ORDER BY est_cost_usd DESC
        """,
        nc_p,
    )

    cc_w, cc_p = build_where_clauses(
        filters, date_col="cc.reported_at", entity_col="so.legal_entity_id", category_col="pr.category_id", prefix="ccd"
    )
    comp_cat_df = run_query(
        f"""
        SELECT cc.complaint_category, cc.severity, COUNT(DISTINCT cc.customer_complaint_id) AS complaints,
               COALESCE(SUM(cr.resolution_cost), 0) AS resolution_cost
        FROM quality.customer_complaints cc
        JOIN product.products pr ON pr.product_id = cc.product_id
        LEFT JOIN sales.sales_orders so ON so.sales_order_id = cc.sales_order_id
        LEFT JOIN quality.complaint_resolutions cr ON cr.customer_complaint_id = cc.customer_complaint_id
        WHERE {cc_w}
        GROUP BY 1, 2 ORDER BY resolution_cost DESC
        """,
        cc_p,
    )

    nc_base = f"""
        SELECT nc.nonconformance_number, nc.detected_at::date AS detected_date, nc.severity,
               pl.plant_code, pr.product_code, nc.quantity_affected, nc.nonconformance_status
        FROM quality.quality_nonconformances nc
        JOIN organization.plants pl ON pl.plant_id = nc.plant_id
        JOIN product.products pr ON pr.product_id = nc.product_id
        WHERE {nc_w}
    """
    nc_df, nc_total = run_paginated_query(nc_base, "detected_date DESC, nonconformance_number DESC", nc_p, page=nc_page, page_size=page_size)
    anomalies = detect_series_anomalies(plant_qual, "plant_code", "defect_rate_pct", "Plant Sample Defect Rate (%)", z_threshold=1.8)

    return {
        "kpis": kpis,
        "trend": trend_df,
        "by_plant": plant_qual,
        "dispositions": disp_df,
        "complaints_by_category": comp_cat_df,
        "nc_page": nc_df,
        "nc_total": nc_total,
        "anomalies": anomalies,
    }
