"""Cross-Functional Intelligence engine covering all 6 enterprise workflows (A-F) and statistical correlations."""

from __future__ import annotations

import math
from typing import Any
import numpy as np
import pandas as pd

from app_core.db import run_query
from app_core.filters import GlobalFilters, build_where_clauses
from analytics.filter_options import mv_where, period_bucket_sql
from analytics.kpi_utils import safe_div, fmt_currency, fmt_number, fmt_pct


def _betacf(a: float, b: float, x: float) -> float:
    """Continued fraction for incomplete beta function (Numerical Recipes)."""
    max_iter = 200
    eps = 3e-14
    fpmin = 1e-30
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c = 1.0
    d = 1.0 - qab * x / qap
    if abs(d) < fpmin:
        d = fpmin
    d = 1.0 / d
    h = d
    for m in range(1, max_iter + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < fpmin:
            d = fpmin
        c = 1.0 + aa / c
        if abs(c) < fpmin:
            c = fpmin
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < fpmin:
            d = fpmin
        c = 1.0 + aa / c
        if abs(c) < fpmin:
            c = fpmin
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < eps:
            break
    return h


def _betainc(a: float, b: float, x: float) -> float:
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    bt = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1.0 - x))
    if x < (a + 1.0) / (a + b + 2.0):
        return bt * _betacf(a, b, x) / a
    return 1.0 - bt * _betacf(b, a, 1.0 - x) / b


def _corr_two_tailed_p(r: float, n: int) -> float:
    """Exact two-tailed p-value for Pearson correlation via Student-t distribution."""
    if n <= 2:
        return 1.0
    if abs(r) >= 1.0 - 1e-12:
        return 0.0
    df = n - 2
    t2 = (r * r * df) / (1.0 - r * r)
    x = df / (df + t2)
    return max(0.0, min(1.0, _betainc(df / 2.0, 0.5, x)))


def _pearson_and_spearman(x: pd.Series, y: pd.Series) -> dict[str, Any]:
    """Compute statistical Pearson & Spearman correlation safely in pure NumPy/Pandas."""
    df = pd.DataFrame({"x": pd.to_numeric(x, errors="coerce"), "y": pd.to_numeric(y, errors="coerce")}).dropna()
    n = len(df)
    if n < 6 or df["x"].std() < 1e-9 or df["y"].std() < 1e-9:
        return {"n": n, "pearson_r": None, "p_value": None, "spearman_rho": None, "significant": False}
    r = float(df["x"].corr(df["y"], method="pearson"))
    rho = float(df["x"].rank(method="average").corr(df["y"].rank(method="average"), method="pearson"))
    p = _corr_two_tailed_p(r, n)
    return {
        "n": n,
        "pearson_r": round(r, 3),
        "p_value": round(p, 4),
        "spearman_rho": round(rho, 3),
        "significant": bool(p < 0.05 and abs(r) >= 0.35),
    }


def get_cross_functional_data(filters: GlobalFilters) -> dict[str, Any]:
    """Compute deterministic end-to-end metrics for all 6 cross-functional workflows (A-F) and linkages."""
    # ------------------------------------------------------------------
    # Workflow A: Procure-to-Pay (PO -> GR -> Inspection -> Inventory -> AP -> Payment)
    # ------------------------------------------------------------------
    pw, pp = mv_where(filters, "p", prefix="cfp")
    p2p_row = run_query(
        f"""
        SELECT COALESCE(SUM(po_count), 0) AS pos,
               COALESCE(SUM(ordered_qty), 0) AS ordered_qty,
               COALESCE(SUM(ordered_net_spend), 0) AS po_spend,
               COALESCE(SUM(received_qty), 0) AS received_qty,
               COALESCE(SUM(accepted_qty), 0) AS accepted_qty,
               COALESCE(SUM(rejected_qty), 0) AS rejected_qty,
               COALESCE(SUM(invoiced_qty), 0) AS invoiced_qty,
               COALESCE(SUM(invoiced_net_amount), 0) AS invoiced_amount,
               COALESCE(SUM(late_lines), 0) AS late_lines
        FROM analytics.mv_procurement_monthly p
        WHERE {pw}
        """,
        pp,
    ).iloc[0]

    ap_w, ap_p = build_where_clauses(filters, date_col="sb.bill_date", entity_col="sb.legal_entity_id", prefix="cfap")
    ap_row = run_query(
        f"""
        SELECT COALESCE(SUM(sb.bill_amount), 0) AS ap_billed,
               COALESCE(SUM(sb.bill_amount - sb.open_amount), 0) AS ap_paid,
               COALESCE(SUM(sb.open_amount), 0) AS ap_open
        FROM finance.supplier_bills sb
        WHERE {ap_w}
        """,
        ap_p,
    ).iloc[0]

    p2p_stages = pd.DataFrame(
        [
            {"stage": "1. PO Ordered", "units": float(p2p_row["ordered_qty"]), "value_usd": float(p2p_row["po_spend"])},
            {"stage": "2. Goods Received", "units": float(p2p_row["received_qty"]), "value_usd": float(p2p_row["po_spend"]) * safe_div(float(p2p_row["received_qty"]), float(p2p_row["ordered_qty"]))},
            {"stage": "3. GR Accepted", "units": float(p2p_row["accepted_qty"]), "value_usd": float(p2p_row["po_spend"]) * safe_div(float(p2p_row["accepted_qty"]), float(p2p_row["ordered_qty"]))},
            {"stage": "4. Supplier Invoiced", "units": float(p2p_row["invoiced_qty"]), "value_usd": float(p2p_row["invoiced_amount"])},
            {"stage": "5. AP Paid", "units": float(p2p_row["invoiced_qty"]) * safe_div(float(ap_row["ap_paid"]), float(ap_row["ap_billed"])), "value_usd": float(ap_row["ap_paid"])},
        ]
    )

    # ------------------------------------------------------------------
    # Workflow B: Plan-to-Produce (BOM -> Material -> Production -> Output -> Quality)
    # ------------------------------------------------------------------
    mw, mp = mv_where(filters, "m", prefix="cfm")
    p2m_row = run_query(
        f"""
        SELECT COALESCE(SUM(planned_qty), 0) AS planned_qty,
               COALESCE(SUM(released_qty), 0) AS released_qty,
               COALESCE(SUM(good_qty), 0) AS good_qty,
               COALESCE(SUM(rejected_qty), 0) AS rejected_qty,
               COALESCE(SUM(consumed_qty), 0) AS consumed_qty,
               COALESCE(SUM(consumed_cost), 0) AS consumed_cost,
               COALESCE(SUM(actual_run_min), 0) AS actual_run_min,
               COALESCE(SUM(std_run_min), 0) AS std_run_min,
               COALESCE(SUM(unplanned_downtime_min), 0) AS unpl_dt_min
        FROM analytics.mv_manufacturing_monthly m
        WHERE {mw}
        """,
        mp,
    ).iloc[0]

    # Expected required BOM consumption for the same filter
    bom_w, bom_p = build_where_clauses(
        filters, date_col="po.actual_start_at", entity_col="pl.legal_entity_id", plant_col="po.plant_id", category_col="pr.category_id", prefix="cfbom"
    )
    bom_req_qty = float(
        run_query(
            f"""
            SELECT COALESCE(SUM(po.released_quantity * bc.quantity_per_output * (1 + bc.scrap_percentage/100.0)), 0) AS req_qty
            FROM manufacturing.production_orders po
            JOIN organization.plants pl ON pl.plant_id = po.plant_id
            JOIN product.products pr ON pr.product_id = po.product_id
            JOIN product.bills_of_materials b ON b.parent_product_id = po.product_id AND b.parent_product_revision_id = po.revision_id
            JOIN product.bom_components bc ON bc.bom_id = b.bom_id
            WHERE bc.is_optional = false AND {bom_w}
            """,
            bom_p,
        ).iloc[0]["req_qty"]
    )
    actual_cons_qty = float(p2m_row["consumed_qty"])
    cons_vs_req_pct = safe_div(actual_cons_qty - bom_req_qty, bom_req_qty) * 100.0
    run_var_pct = safe_div(float(p2m_row["actual_run_min"]) - float(p2m_row["std_run_min"]), float(p2m_row["std_run_min"])) * 100.0

    # ------------------------------------------------------------------
    # Workflow C: Order-to-Cash (Order -> Shipment -> Invoice -> AR -> Receipt)
    # ------------------------------------------------------------------
    sw, sp = mv_where(filters, "s", has_plant=False, prefix="cfs")
    o2c_row = run_query(
        f"""
        SELECT COALESCE(SUM(ordered_qty), 0) AS ordered_qty,
               COALESCE(SUM(ordered_net_amount), 0) AS ordered_val,
               COALESCE(SUM(shipped_qty), 0) AS shipped_qty,
               COALESCE(SUM(shipped_amount), 0) AS shipped_val,
               COALESCE(SUM(invoiced_qty), 0) AS invoiced_qty,
               COALESCE(SUM(invoiced_amount), 0) AS invoiced_val
        FROM analytics.mv_sales_monthly s
        WHERE {sw}
        """,
        sp,
    ).iloc[0]
    ar_w, ar_p = build_where_clauses(filters, date_col="ci.invoice_date", entity_col="ci.legal_entity_id", prefix="cfar")
    ar_row = run_query(
        f"""
        SELECT COALESCE(SUM(ci.invoice_amount), 0) AS ar_billed,
               COALESCE(SUM(ci.invoice_amount - ci.open_amount), 0) AS ar_collected,
               COALESCE(SUM(ci.open_amount), 0) AS ar_open
        FROM finance.customer_invoices ci
        WHERE {ar_w}
        """,
        ar_p,
    ).iloc[0]

    o2c_stages = pd.DataFrame(
        [
            {"stage": "1. Sales Ordered", "units": float(o2c_row["ordered_qty"]), "value_usd": float(o2c_row["ordered_val"])},
            {"stage": "2. Shipped", "units": float(o2c_row["shipped_qty"]), "value_usd": float(o2c_row["shipped_val"])},
            {"stage": "3. Billed (Ex-Tax)", "units": float(o2c_row["invoiced_qty"]), "value_usd": float(o2c_row["invoiced_val"])},
            {"stage": "4. AR Cash Collected", "units": float(o2c_row["invoiced_qty"]) * safe_div(float(ar_row["ar_collected"]), float(ar_row["ar_billed"])), "value_usd": float(ar_row["ar_collected"])},
        ]
    )

    # ------------------------------------------------------------------
    # Workflow D: Quality-to-Profitability (Defects -> Scrap -> Rework -> Warranty -> Returns -> Revenue)
    # ------------------------------------------------------------------
    sr_w, sr_p = build_where_clauses(
        filters, date_col="sr.recorded_at", entity_col="pl.legal_entity_id", plant_col="po.plant_id", category_col="pr.category_id", prefix="cfsr"
    )
    sr_row = run_query(
        f"""
        SELECT COALESCE(SUM(CASE WHEN sr.disposition_type='Scrap' THEN sr.estimated_cost ELSE 0 END), 0) AS scrap_cost,
               COALESCE(SUM(CASE WHEN sr.disposition_type='Rework' THEN sr.estimated_cost ELSE 0 END), 0) AS rework_cost
        FROM manufacturing.scrap_rework sr
        JOIN manufacturing.production_orders po ON po.production_order_id = sr.production_order_id
        JOIN organization.plants pl ON pl.plant_id = po.plant_id
        JOIN product.products pr ON pr.product_id = sr.product_id
        WHERE {sr_w}
        """,
        sr_p,
    ).iloc[0]

    cc_w, cc_p = build_where_clauses(
        filters, date_col="cc.reported_at", entity_col="so.legal_entity_id", category_col="pr.category_id", prefix="cfcc"
    )
    warranty_cost = float(
        run_query(
            f"""
            SELECT COALESCE(SUM(cr.resolution_cost), 0) AS w
            FROM quality.complaint_resolutions cr
            JOIN quality.customer_complaints cc ON cc.customer_complaint_id = cr.customer_complaint_id
            JOIN product.products pr ON pr.product_id = cc.product_id
            LEFT JOIN sales.sales_orders so ON so.sales_order_id = cc.sales_order_id
            WHERE {cc_w}
            """,
            cc_p,
        ).iloc[0]["w"]
    )

    sret_w, sret_p = build_where_clauses(
        filters, date_col="sr.return_date", entity_col="so.legal_entity_id", category_col="pr.category_id", prefix="cfsret"
    )
    sales_ret_cost = float(
        run_query(
            f"""
            SELECT COALESCE(SUM(srl.returned_quantity * COALESCE(srl.unit_credit_amount, 0)), 0) AS c
            FROM sales.sales_return_lines srl
            JOIN sales.sales_returns sr ON sr.sales_return_id = srl.sales_return_id
            JOIN product.products pr ON pr.product_id = srl.product_id
            LEFT JOIN sales.sales_orders so ON so.sales_order_id = sr.sales_order_id
            WHERE {sret_w}
            """,
            sret_p,
        ).iloc[0]["c"]
    )
    total_copq = float(sr_row["scrap_cost"]) + float(sr_row["rework_cost"]) + warranty_cost + sales_ret_cost
    rev_base = float(o2c_row["invoiced_val"])
    copq_pct_rev = safe_div(total_copq, rev_base) * 100.0

    q2p_df = pd.DataFrame(
        [
            {"cost_component": "Scrap Loss", "cost_usd": float(sr_row["scrap_cost"])},
            {"cost_component": "Rework Expense", "cost_usd": float(sr_row["rework_cost"])},
            {"cost_component": "Customer Warranty & Field Service", "cost_usd": warranty_cost},
            {"cost_component": "Sales Return Credits", "cost_usd": sales_ret_cost},
        ]
    )

    # ------------------------------------------------------------------
    # Workflow E: Inventory-to-Working-Capital (DIO + DSO - DPO = CCC)
    # ------------------------------------------------------------------
    inv_w, inv_p = build_where_clauses(
        filters, entity_col="pl.legal_entity_id", plant_col="w.plant_id", category_col="pr.category_id", prefix="cfinv"
    )
    inv_val = float(
        run_query(
            f"""
            SELECT COALESCE(SUM(ib.on_hand_quantity * COALESCE(c.avg_unit_cost, 0)), 0) AS v
            FROM inventory.inventory_balances ib
            JOIN inventory.warehouses w ON w.warehouse_id = ib.warehouse_id
            JOIN organization.plants pl ON pl.plant_id = w.plant_id
            JOIN product.products pr ON pr.product_id = ib.product_id
            LEFT JOIN analytics.mv_product_unit_cost c ON c.product_id = ib.product_id
            WHERE {inv_w}
            """,
            inv_p,
        ).iloc[0]["v"]
    )
    imw, imp = mv_where(filters, "im", prefix="cfim")
    issue_val = float(
        run_query(
            f"""
            SELECT COALESCE(SUM(CASE WHEN transaction_type IN ('Component issue','Customer shipment') THEN gross_value ELSE 0 END), 0) AS v
            FROM analytics.mv_inventory_monthly im
            WHERE {imw}
            """,
            imp,
        ).iloc[0]["v"]
    )
    ann_factor = 365.25 / max(1, filters.period_days)
    dio = safe_div(inv_val, (issue_val * ann_factor) / 365.25) if issue_val > 0 else 0.0
    dso = safe_div(float(ar_row["ar_open"]), (float(ar_row["ar_billed"]) * ann_factor) / 365.25) if float(ar_row["ar_billed"]) > 0 else 0.0
    dpo = safe_div(float(ap_row["ap_open"]), (float(ap_row["ap_billed"]) * ann_factor) / 365.25) if float(ap_row["ap_billed"]) > 0 else 0.0
    # Also actual transaction-level settlement days
    ar_settle_days = float(
        run_query(
            f"SELECT COALESCE(AVG(ra.allocation_date - ci.invoice_date), 0) AS d FROM finance.receipt_allocations ra JOIN finance.customer_invoices ci ON ci.ar_invoice_id=ra.ar_invoice_id WHERE {ar_w}",
            ar_p,
        ).iloc[0]["d"]
    )
    ap_settle_days = float(
        run_query(
            f"SELECT COALESCE(AVG(pa.allocation_date - sb.bill_date), 0) AS d FROM finance.supplier_payment_allocations pa JOIN finance.supplier_bills sb ON sb.ap_bill_id=pa.ap_bill_id WHERE {ap_w}",
            ap_p,
        ).iloc[0]["d"]
    )
    ccc_days = dio + ar_settle_days - ap_settle_days

    # ------------------------------------------------------------------
    # Workflow F: Workforce-to-Production (Plant-level Attendance & Overtime vs Output & Yield)
    # ------------------------------------------------------------------
    aw, ap_w = mv_where(filters, "a", has_category=False, prefix="cfa")
    w2p_df = run_query(
        f"""
        WITH att AS (
            SELECT plant_id,
                   SUM(scheduled_shifts) AS sched_shifts,
                   SUM(present_shifts) AS present_shifts,
                   SUM(absent_shifts) AS absent_shifts,
                   SUM(overtime_minutes)/60.0 AS overtime_hours
            FROM analytics.mv_attendance_monthly a
            WHERE {aw}
            GROUP BY plant_id
        ),
        mfg AS (
            SELECT plant_id,
                   SUM(order_count) AS orders,
                   SUM(good_qty) AS good_qty,
                   SUM(rejected_qty) AS rejected_qty,
                   SUM(scrap_cost + rework_cost) AS quality_loss,
                   SUM(unplanned_downtime_min)/60.0 AS unplanned_dt_hours
            FROM analytics.mv_manufacturing_monthly m
            WHERE {mw}
            GROUP BY plant_id
        ),
        proc AS (
            SELECT plant_id,
                   SUM(ordered_net_spend) AS proc_spend,
                   SUM(rejected_qty) AS gr_rejected_qty
            FROM analytics.mv_procurement_monthly p
            WHERE {pw}
            GROUP BY plant_id
        )
        SELECT pl.plant_code, pl.plant_name, pl.plant_type,
               COALESCE(mfg.orders, 0) AS orders,
               COALESCE(att.present_shifts, 0) AS present_shifts,
               ROUND(COALESCE(att.present_shifts, 0)*100.0/NULLIF(att.sched_shifts, 0), 3) AS attendance_rate_pct,
               ROUND(COALESCE(att.overtime_hours, 0), 1) AS overtime_hours,
               COALESCE(mfg.good_qty, 0) AS good_qty,
               COALESCE(mfg.rejected_qty, 0) AS mfg_rejected_qty,
               ROUND(COALESCE(mfg.rejected_qty, 0)*100.0/NULLIF(mfg.good_qty+mfg.rejected_qty, 0), 3) AS mfg_reject_pct,
               ROUND(COALESCE(mfg.good_qty, 0)/NULLIF(att.present_shifts, 0), 4) AS output_per_present_shift,
               COALESCE(mfg.quality_loss, 0) AS quality_loss,
               COALESCE(mfg.unplanned_dt_hours, 0) AS unplanned_dt_hours,
               COALESCE(proc.proc_spend, 0) AS proc_spend,
               COALESCE(proc.gr_rejected_qty, 0) AS gr_rejected_qty
        FROM organization.plants pl
        LEFT JOIN att ON att.plant_id = pl.plant_id
        LEFT JOIN mfg ON mfg.plant_id = pl.plant_id
        LEFT JOIN proc ON proc.plant_id = pl.plant_id
        WHERE COALESCE(mfg.good_qty, 0) > 0 OR COALESCE(att.present_shifts, 0) > 0
        ORDER BY mfg_reject_pct DESC
        """,
        {**ap_w, **mp, **pp},
    )

    # Monthly cross-functional trend across Revenue, Procurement, Inventory Outflows, Good Output, Overtime
    bucket_s = period_bucket_sql("s.month_start", filters.granularity)
    bucket_p = period_bucket_sql("p.month_start", filters.granularity)
    bucket_m = period_bucket_sql("m.month_start", filters.granularity)
    bucket_a = period_bucket_sql("a.month_start", filters.granularity)

    s_ts = run_query(f"SELECT {bucket_s} AS period, SUM(invoiced_amount) AS revenue, SUM(shipped_qty - invoiced_qty) AS unbilled_units FROM analytics.mv_sales_monthly s WHERE {sw} GROUP BY 1", sp)
    p_ts = run_query(f"SELECT {bucket_p} AS period, SUM(ordered_net_spend) AS proc_spend FROM analytics.mv_procurement_monthly p WHERE {pw} GROUP BY 1", pp)
    m_ts = run_query(f"SELECT {bucket_m} AS period, SUM(good_qty) AS good_qty, SUM(rejected_qty) AS rej_qty, SUM(scrap_cost + rework_cost) AS copq_mfg FROM analytics.mv_manufacturing_monthly m WHERE {mw} GROUP BY 1", mp)
    a_ts = run_query(f"SELECT {bucket_a} AS period, SUM(overtime_minutes)/60.0 AS overtime_hours FROM analytics.mv_attendance_monthly a WHERE {aw} GROUP BY 1", ap_w)

    monthly_cross = (
        s_ts.merge(p_ts, on="period", how="outer")
        .merge(m_ts, on="period", how="outer")
        .merge(a_ts, on="period", how="outer")
        .fillna(0)
        .sort_values("period")
    )

    # Cross-Workflow Statistical Correlation Tests (Plant-level & Period-level)
    correlations = [
        {
            "relationship": "Plant Overtime Hours vs Good Production Output",
            "grain": "Plant (Cross-Sectional)",
            **_pearson_and_spearman(w2p_df["overtime_hours"], w2p_df["good_qty"]),
        },
        {
            "relationship": "Plant Attendance Rate vs Output per Shift",
            "grain": "Plant (Cross-Sectional)",
            **_pearson_and_spearman(w2p_df["attendance_rate_pct"], w2p_df["output_per_present_shift"]),
        },
        {
            "relationship": "Plant Unplanned Downtime vs Manufacturing Rejection %",
            "grain": "Plant (Cross-Sectional)",
            **_pearson_and_spearman(w2p_df["unplanned_dt_hours"], w2p_df["mfg_reject_pct"]),
        },
        {
            "relationship": "Plant GR Rejected Units vs Manufacturing Quality Loss",
            "grain": "Plant (Cross-Sectional)",
            **_pearson_and_spearman(w2p_df["gr_rejected_qty"], w2p_df["quality_loss"]),
        },
        {
            "relationship": "Period Procurement Spend vs Period Good Production",
            "grain": f"Time Series ({filters.granularity})",
            **_pearson_and_spearman(monthly_cross["proc_spend"], monthly_cross["good_qty"]),
        },
        {
            "relationship": "Period Good Production vs Period Invoiced Revenue",
            "grain": f"Time Series ({filters.granularity})",
            **_pearson_and_spearman(monthly_cross["good_qty"], monthly_cross["revenue"]),
        },
    ]

    return {
        "p2p": {
            "stages": p2p_stages,
            "po_spend": float(p2p_row["po_spend"]),
            "gr_reject_pct": safe_div(float(p2p_row["rejected_qty"]), float(p2p_row["received_qty"])) * 100.0,
            "ap_open": float(ap_row["ap_open"]),
            "late_lines": int(p2p_row["late_lines"]),
        },
        "p2m": {
            "planned_qty": float(p2m_row["planned_qty"]),
            "released_qty": float(p2m_row["released_qty"]),
            "good_qty": float(p2m_row["good_qty"]),
            "rejected_qty": float(p2m_row["rejected_qty"]),
            "bom_required_qty": bom_req_qty,
            "actual_consumed_qty": actual_cons_qty,
            "cons_variance_pct": cons_vs_req_pct,
            "run_var_pct": run_var_pct,
            "unplanned_dt_hours": float(p2m_row["unpl_dt_min"]) / 60.0,
        },
        "o2c": {
            "stages": o2c_stages,
            "unbilled_units": float(o2c_row["shipped_qty"]) - float(o2c_row["invoiced_qty"]),
            "unbilled_pct": safe_div(float(o2c_row["shipped_qty"]) - float(o2c_row["invoiced_qty"]), float(o2c_row["shipped_qty"])) * 100.0,
            "ar_open": float(ar_row["ar_open"]),
            "collection_pct": safe_div(float(ar_row["ar_collected"]), float(ar_row["ar_billed"])) * 100.0,
        },
        "q2p": {
            "breakdown": q2p_df,
            "total_copq": total_copq,
            "copq_pct_revenue": copq_pct_rev,
        },
        "i2wc": {
            "inventory_value": inv_val,
            "dio_days": dio,
            "ar_settlement_days": ar_settle_days,
            "ap_settlement_days": ap_settle_days,
            "dso_open_days": dso,
            "dpo_open_days": dpo,
            "ccc_days": ccc_days,
        },
        "w2p": w2p_df,
        "monthly_cross": monthly_cross,
        "correlations": pd.DataFrame(correlations),
    }
