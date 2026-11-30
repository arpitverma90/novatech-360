"""Deterministic analytics for Executive Overview, Organisation, and Product workspaces."""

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


def _exec_period_metrics(filters: GlobalFilters, use_prior: bool = False) -> dict[str, float]:
    sw, sp = mv_where(filters, "s", has_plant=False, use_prior=use_prior, prefix="es")
    sales_df = run_query(
        f"""
        SELECT COALESCE(SUM(invoiced_amount), 0) AS invoiced_rev,
               COALESCE(SUM(ordered_net_amount), 0) AS order_intake,
               COALESCE(SUM(shipped_qty), 0) AS shipped_qty,
               COALESCE(SUM(ordered_qty), 0) AS ordered_qty,
               COALESCE(SUM(invoiced_qty), 0) AS invoiced_qty
        FROM analytics.mv_sales_monthly s
        WHERE {sw}
        """,
        sp,
    )

    pw, pp = mv_where(filters, "p", use_prior=use_prior, prefix="ep")
    proc_df = run_query(
        f"""
        SELECT COALESCE(SUM(ordered_net_spend), 0) AS po_spend,
               COALESCE(SUM(received_qty), 0) AS rec_qty,
               COALESCE(SUM(rejected_qty), 0) AS gr_rej_qty
        FROM analytics.mv_procurement_monthly p
        WHERE {pw}
        """,
        pp,
    )

    mw, mp = mv_where(filters, "m", use_prior=use_prior, prefix="em")
    mfg_df = run_query(
        f"""
        SELECT COALESCE(SUM(good_qty), 0) AS good_qty,
               COALESCE(SUM(rejected_qty), 0) AS mfg_rej_qty,
               COALESCE(SUM(scrap_cost), 0) AS scrap_cost,
               COALESCE(SUM(rework_cost), 0) AS rework_cost,
               COALESCE(SUM(unplanned_downtime_min), 0) AS unplanned_dt_min
        FROM analytics.mv_manufacturing_monthly m
        WHERE {mw}
        """,
        mp,
    )

    aw, ap = mv_where(filters, "a", has_category=False, use_prior=use_prior, prefix="ea")
    att_df = run_query(
        f"""
        SELECT COALESCE(SUM(scheduled_shifts), 0) AS sched,
               COALESCE(SUM(present_shifts), 0) AS pres,
               COALESCE(SUM(overtime_minutes), 0) AS ot_min
        FROM analytics.mv_attendance_monthly a
        WHERE {aw}
        """,
        ap,
    )

    s_row = sales_df.iloc[0]
    p_row = proc_df.iloc[0]
    m_row = mfg_df.iloc[0]
    a_row = att_df.iloc[0]

    good_qty = float(m_row["good_qty"])
    mfg_rej = float(m_row["mfg_rej_qty"])
    yield_pct = safe_div(good_qty, good_qty + mfg_rej) * 100.0
    att_pct = safe_div(float(a_row["pres"]), float(a_row["sched"])) * 100.0
    unbilled_pct = safe_div(float(s_row["shipped_qty"]) - float(s_row["invoiced_qty"]), float(s_row["shipped_qty"])) * 100.0

    return {
        "invoiced_rev": float(s_row["invoiced_rev"]),
        "order_intake": float(s_row["order_intake"]),
        "po_spend": float(p_row["po_spend"]),
        "good_qty": good_qty,
        "yield_pct": yield_pct,
        "scrap_rework_cost": float(m_row["scrap_cost"]) + float(m_row["rework_cost"]),
        "attendance_pct": att_pct,
        "overtime_hours": float(a_row["ot_min"]) / 60.0,
        "unbilled_ship_pct": unbilled_pct,
        "unplanned_dt_hours": float(m_row["unplanned_dt_min"]) / 60.0,
    }


def get_executive_data(filters: GlobalFilters) -> dict[str, Any]:
    """Concise, management-level enterprise KPIs, trends, and entity summary."""
    curr = _exec_period_metrics(filters, use_prior=False)
    prior = _exec_period_metrics(filters, use_prior=True) if filters.comparison_mode != "None" else {}

    # Open AR / AP snapshot filtered by entity & date window
    ar_w, ar_p = build_where_clauses(filters, date_col="invoice_date", entity_col="legal_entity_id", prefix="ear")
    open_ar = float(run_query(f"SELECT COALESCE(SUM(open_amount), 0) AS v FROM finance.customer_invoices WHERE {ar_w}", ar_p).iloc[0]["v"])

    ap_w, ap_p = build_where_clauses(filters, date_col="bill_date", entity_col="legal_entity_id", prefix="eap")
    open_ap = float(run_query(f"SELECT COALESCE(SUM(open_amount), 0) AS v FROM finance.supplier_bills WHERE {ap_w}", ap_p).iloc[0]["v"])

    # Closing Inventory Value snapshot (filtered by entity/plant/category)
    inv_w, inv_p = build_where_clauses(
        filters, entity_col="pl.legal_entity_id", plant_col="w.plant_id", category_col="pr.category_id", prefix="einv"
    )
    inv_val_df = run_query(
        f"""
        SELECT COALESCE(SUM(ib.on_hand_quantity * COALESCE(c.avg_unit_cost, 0)), 0) AS inv_val,
               COALESCE(SUM(ib.on_hand_quantity), 0) AS inv_units
        FROM inventory.inventory_balances ib
        JOIN inventory.warehouses w ON w.warehouse_id = ib.warehouse_id
        JOIN organization.plants pl ON pl.plant_id = w.plant_id
        JOIN product.products pr ON pr.product_id = ib.product_id
        LEFT JOIN analytics.mv_product_unit_cost c ON c.product_id = ib.product_id
        WHERE {inv_w}
        """,
        inv_p,
    )
    inv_value = float(inv_val_df.iloc[0]["inv_val"])

    kpis = [
        evaluate_kpi("invoiced_rev", "Invoiced Revenue (Ex-Tax)", curr["invoiced_rev"], fmt_currency(curr["invoiced_rev"]),
                     prior.get("invoiced_rev"), "USD", True, source_tables=("sales.sales_invoices", "analytics.mv_sales_monthly")),
        evaluate_kpi("po_spend", "Procurement Spend", curr["po_spend"], fmt_currency(curr["po_spend"]),
                     prior.get("po_spend"), "USD", False, source_tables=("procurement.purchase_orders", "analytics.mv_procurement_monthly")),
        evaluate_kpi("good_qty", "Good Production Output", curr["good_qty"], fmt_number(curr["good_qty"]),
                     prior.get("good_qty"), "Units", True, source_tables=("manufacturing.production_outputs", "analytics.mv_manufacturing_monthly")),
        evaluate_kpi("yield_pct", "Production Yield Rate", curr["yield_pct"], fmt_pct(curr["yield_pct"]),
                     prior.get("yield_pct"), "%", True, warn_threshold=98.5, bad_threshold=97.5,
                     source_tables=("manufacturing.production_outputs",)),
        evaluate_kpi("attendance_pct", "Workforce Attendance", curr["attendance_pct"], fmt_pct(curr["attendance_pct"]),
                     prior.get("attendance_pct"), "%", True, warn_threshold=98.0, bad_threshold=95.0,
                     source_tables=("organization.employee_attendance", "analytics.mv_attendance_monthly")),
        evaluate_kpi("open_ar", "Open Receivables (AR)", open_ar, fmt_currency(open_ar),
                     None, "USD", False, source_tables=("finance.customer_invoices",)),
        evaluate_kpi("open_ap", "Open Payables (AP)", open_ap, fmt_currency(open_ap),
                     None, "USD", True, source_tables=("finance.supplier_bills",)),
        evaluate_kpi("inv_value", "Closing Inventory Value", inv_value, fmt_currency(inv_value),
                     None, "USD", False, source_tables=("inventory.inventory_balances", "analytics.mv_product_unit_cost")),
    ]

    # Trend series: Revenue vs Procurement Spend vs Scrap/Rework
    sw, sp = mv_where(filters, "s", has_plant=False, prefix="ets")
    pw, pp = mv_where(filters, "p", prefix="etp")
    mw, mp = mv_where(filters, "m", prefix="etm")
    bucket_s = period_bucket_sql("s.month_start", filters.granularity)
    bucket_p = period_bucket_sql("p.month_start", filters.granularity)
    bucket_m = period_bucket_sql("m.month_start", filters.granularity)

    rev_ts = run_query(
        f"SELECT {bucket_s} AS period, SUM(invoiced_amount) AS revenue, SUM(ordered_net_amount) AS order_intake FROM analytics.mv_sales_monthly s WHERE {sw} GROUP BY 1 ORDER BY 1",
        sp,
    )
    proc_ts = run_query(
        f"SELECT {bucket_p} AS period, SUM(ordered_net_spend) AS proc_spend FROM analytics.mv_procurement_monthly p WHERE {pw} GROUP BY 1 ORDER BY 1",
        pp,
    )
    mfg_ts = run_query(
        f"SELECT {bucket_m} AS period, SUM(good_qty) AS good_qty, SUM(scrap_cost + rework_cost) AS quality_loss FROM analytics.mv_manufacturing_monthly m WHERE {mw} GROUP BY 1 ORDER BY 1",
        mp,
    )
    trend_df = rev_ts.merge(proc_ts, on="period", how="outer").merge(mfg_ts, on="period", how="outer").fillna(0).sort_values("period")

    # Legal entity scoreboard
    ent_sales = run_query(
        f"""
        SELECT le.legal_entity_id, le.entity_code, le.entity_name,
               COALESCE(SUM(s.invoiced_amount), 0) AS revenue
        FROM organization.legal_entities le
        LEFT JOIN analytics.mv_sales_monthly s ON s.legal_entity_id = le.legal_entity_id AND {sw}
        GROUP BY 1, 2, 3
        ORDER BY 4 DESC
        """,
        sp,
    )
    ent_mfg = run_query(
        f"""
        SELECT m.legal_entity_id,
               COALESCE(SUM(m.good_qty), 0) AS good_qty,
               COALESCE(SUM(m.rejected_qty), 0) AS rej_qty,
               COALESCE(SUM(m.scrap_cost + m.rework_cost), 0) AS quality_loss
        FROM analytics.mv_manufacturing_monthly m
        WHERE {mw}
        GROUP BY 1
        """,
        mp,
    )
    entity_df = ent_sales.merge(ent_mfg, on="legal_entity_id", how="left").fillna(0)
    entity_df["yield_pct"] = entity_df.apply(
        lambda r: safe_div(r["good_qty"], r["good_qty"] + r["rej_qty"]) * 100.0, axis=1
    )

    anomalies = detect_series_anomalies(entity_df, "entity_name", "quality_loss", "Entity Quality Loss (USD)", z_threshold=1.8)
    return {
        "kpis": kpis,
        "trend": trend_df,
        "entity_summary": entity_df,
        "anomalies": anomalies,
        "extra": {
            "unbilled_ship_pct": curr["unbilled_ship_pct"],
            "scrap_rework_cost": curr["scrap_rework_cost"],
            "overtime_hours": curr["overtime_hours"],
            "unplanned_dt_hours": curr["unplanned_dt_hours"],
        },
    }


def _org_period_metrics(filters: GlobalFilters, use_prior: bool = False) -> dict[str, float]:
    aw, ap = mv_where(filters, "a", has_category=False, use_prior=use_prior, prefix="oa")
    df = run_query(
        f"""
        SELECT COALESCE(SUM(scheduled_shifts), 0) AS sched,
               COALESCE(SUM(present_shifts), 0) AS pres,
               COALESCE(SUM(absent_shifts), 0) AS abs_cnt,
               COALESCE(SUM(overtime_minutes), 0) AS ot_min
        FROM analytics.mv_attendance_monthly a
        WHERE {aw}
        """,
        ap,
    )
    r = df.iloc[0]
    sched = float(r["sched"])
    pres = float(r["pres"])
    ot_hrs = float(r["ot_min"]) / 60.0
    return {
        "scheduled": sched,
        "present": pres,
        "absent": float(r["abs_cnt"]),
        "att_rate": safe_div(pres, sched) * 100.0,
        "absent_rate": safe_div(float(r["abs_cnt"]), sched) * 100.0,
        "overtime_hours": ot_hrs,
        "ot_min_per_shift": safe_div(float(r["ot_min"]), pres),
    }


def get_organisation_data(filters: GlobalFilters, roster_page: int = 1, page_size: int = 20) -> dict[str, Any]:
    """Organisation workspace analytics: workforce, attendance, shifts, plants, and overtime."""
    curr = _org_period_metrics(filters, False)
    prior = _org_period_metrics(filters, True) if filters.comparison_mode != "None" else {}

    ew, ep = build_where_clauses(filters, entity_col="e.legal_entity_id", plant_col="e.plant_id", prefix="oe")
    emp_cnt = int(run_query(f"SELECT COUNT(*) AS c FROM organization.employees e WHERE e.employment_status='Active' AND {ew}", ep).iloc[0]["c"])

    pw_c, pp_c = build_where_clauses(filters, entity_col="p.legal_entity_id", plant_col="p.plant_id", prefix="op")
    cap_df = run_query(
        f"SELECT COUNT(*) AS plant_cnt, COALESCE(SUM(production_capacity_units), 0) AS cap FROM organization.plants p WHERE {pw_c}",
        pp_c,
    )
    plant_cnt = int(cap_df.iloc[0]["plant_cnt"])
    plant_cap = float(cap_df.iloc[0]["cap"])

    kpis = [
        evaluate_kpi("headcount", "Active Workforce", emp_cnt, fmt_number(emp_cnt), None, "Employees", True,
                     source_tables=("organization.employees",)),
        evaluate_kpi("plants", "Operating Plants", plant_cnt, str(plant_cnt), None, "Plants", True,
                     source_tables=("organization.plants",)),
        evaluate_kpi("att_rate", "Attendance Rate", curr["att_rate"], fmt_pct(curr["att_rate"]),
                     prior.get("att_rate"), "%", True, warn_threshold=98.0, bad_threshold=95.0,
                     source_tables=("organization.employee_attendance", "analytics.mv_attendance_monthly")),
        evaluate_kpi("absent_rate", "Absenteeism Rate", curr["absent_rate"], fmt_pct(curr["absent_rate"]),
                     prior.get("absent_rate"), "%", False, warn_threshold=2.0, bad_threshold=5.0,
                     source_tables=("organization.employee_attendance",)),
        evaluate_kpi("ot_hours", "Total Overtime Hours", curr["overtime_hours"], fmt_number(curr["overtime_hours"], 1),
                     prior.get("overtime_hours"), "Hours", False,
                     source_tables=("organization.employee_attendance",)),
        evaluate_kpi("ot_per_shift", "Avg Overtime / Shift", curr["ot_min_per_shift"], f"{curr['ot_min_per_shift']:.2f} min",
                     prior.get("ot_min_per_shift"), "min", False,
                     source_tables=("organization.employee_attendance",)),
        evaluate_kpi("plant_cap", "Rated Plant Capacity", plant_cap, fmt_number(plant_cap), None, "Units", True,
                     source_tables=("organization.plants",)),
    ]

    aw, ap = mv_where(filters, "a", has_category=False, prefix="ots")
    bucket = period_bucket_sql("a.month_start", filters.granularity)
    trend_df = run_query(
        f"""
        SELECT {bucket} AS period,
               SUM(present_shifts) AS present_shifts,
               SUM(absent_shifts) AS absent_shifts,
               SUM(scheduled_shifts) AS scheduled_shifts,
               SUM(overtime_minutes)/60.0 AS overtime_hours
        FROM analytics.mv_attendance_monthly a
        WHERE {aw}
        GROUP BY 1 ORDER BY 1
        """,
        ap,
    )
    trend_df["attendance_rate"] = trend_df.apply(lambda r: safe_div(r["present_shifts"], r["scheduled_shifts"]) * 100.0, axis=1)

    dept_df = run_query(
        f"""
        SELECT a.department_type,
               SUM(a.scheduled_shifts) AS scheduled_shifts,
               SUM(a.present_shifts) AS present_shifts,
               SUM(a.absent_shifts) AS absent_shifts,
               ROUND(SUM(a.present_shifts)*100.0/NULLIF(SUM(a.scheduled_shifts),0), 3) AS attendance_rate,
               ROUND(SUM(a.overtime_minutes)/60.0, 1) AS overtime_hours
        FROM analytics.mv_attendance_monthly a
        WHERE {aw}
        GROUP BY 1 ORDER BY overtime_hours DESC
        """,
        ap,
    )

    shift_df = run_query(
        f"""
        SELECT sh.shift_name, sh.crosses_midnight,
               SUM(a.scheduled_shifts) AS scheduled_shifts,
               SUM(a.present_shifts) AS present_shifts,
               ROUND(SUM(a.present_shifts)*100.0/NULLIF(SUM(a.scheduled_shifts),0), 3) AS attendance_rate,
               ROUND(SUM(a.overtime_minutes)/60.0, 1) AS overtime_hours
        FROM analytics.mv_attendance_monthly a
        JOIN organization.shifts sh ON sh.shift_id = a.shift_id
        WHERE {aw}
        GROUP BY 1, 2 ORDER BY 1
        """,
        ap,
    )

    plant_df = run_query(
        f"""
        SELECT p.plant_code, p.plant_name, p.plant_type,
               SUM(a.scheduled_shifts) AS scheduled_shifts,
               SUM(a.absent_shifts) AS absent_shifts,
               ROUND(SUM(a.present_shifts)*100.0/NULLIF(SUM(a.scheduled_shifts),0), 3) AS attendance_rate,
               ROUND(SUM(a.overtime_minutes)/60.0, 1) AS overtime_hours
        FROM analytics.mv_attendance_monthly a
        JOIN organization.plants p ON p.plant_id = a.plant_id
        WHERE {aw}
        GROUP BY 1, 2, 3 ORDER BY overtime_hours DESC
        """,
        ap,
    )

    roster_base = f"""
        SELECT e.employee_number, e.first_name || ' ' || e.last_name AS employee_name,
               e.job_title, e.grade_code, d.department_name, p.plant_code, le.entity_name, e.hire_date
        FROM organization.employees e
        JOIN organization.departments d ON d.department_id = e.department_id
        LEFT JOIN organization.plants p ON p.plant_id = e.plant_id
        JOIN organization.legal_entities le ON le.legal_entity_id = e.legal_entity_id
        WHERE {ew}
    """
    roster_df, roster_total = run_paginated_query(roster_base, "employee_number ASC", ep, page=roster_page, page_size=page_size)

    anomalies = detect_series_anomalies(plant_df, "plant_code", "overtime_hours", "Plant Overtime Hours", z_threshold=2.0)
    anomalies += detect_series_anomalies(plant_df, "plant_code", "attendance_rate", "Plant Attendance Rate (%)", z_threshold=2.0, higher_is_bad=False)

    return {
        "kpis": kpis,
        "trend": trend_df,
        "by_department": dept_df,
        "by_shift": shift_df,
        "by_plant": plant_df,
        "roster_page": roster_df,
        "roster_total": roster_total,
        "anomalies": anomalies,
    }


def get_product_data(filters: GlobalFilters, sku_page: int = 1, page_size: int = 20) -> dict[str, Any]:
    """Product & BOM engineering workspace analytics."""
    pw, pp = build_where_clauses(filters, category_col="p.category_id", prefix="pr")
    sku_summary = run_query(
        f"""
        SELECT COUNT(*) AS total_skus,
               SUM(CASE WHEN p.make_or_buy = 'Make' THEN 1 ELSE 0 END) AS make_skus,
               SUM(CASE WHEN p.make_or_buy = 'Buy' THEN 1 ELSE 0 END) AS buy_skus,
               SUM(CASE WHEN p.lot_controlled THEN 1 ELSE 0 END) AS lot_skus
        FROM product.products p
        WHERE {pw}
        """,
        pp,
    ).iloc[0]

    rev_df = run_query(
        f"""
        SELECT pr.revision_status, COUNT(*) AS cnt
        FROM product.product_revisions pr
        JOIN product.products p ON p.product_id = pr.product_id
        WHERE {pw}
        GROUP BY 1
        """,
        pp,
    )
    released_revs = int(rev_df.loc[rev_df["revision_status"] == "Released", "cnt"].sum()) if not rev_df.empty else 0

    bom_df = run_query(
        f"""
        SELECT COUNT(DISTINCT b.bom_id) AS bom_count,
               COUNT(bc.bom_component_id) AS comp_lines,
               SUM(CASE WHEN NOT bc.is_optional THEN 1 ELSE 0 END) AS req_lines,
               SUM(CASE WHEN bc.is_optional THEN 1 ELSE 0 END) AS opt_lines,
               ROUND(AVG(bc.scrap_percentage), 3) AS avg_scrap_pct
        FROM product.bills_of_materials b
        JOIN product.products p ON p.product_id = b.parent_product_id
        JOIN product.bom_components bc ON bc.bom_id = b.bom_id
        WHERE b.bom_status = 'Released' AND {pw}
        """,
        pp,
    ).iloc[0]

    pps_w, pps_p = build_where_clauses(filters, entity_col="pl.legal_entity_id", plant_col="pps.plant_id", category_col="p.category_id", prefix="pps")
    mrp_df = run_query(
        f"""
        SELECT ROUND(AVG(pps.lead_time_days), 1) AS avg_lt,
               COALESCE(SUM(pps.safety_stock_quantity), 0) AS total_safety_stock
        FROM product.product_plant_settings pps
        JOIN product.products p ON p.product_id = pps.product_id
        JOIN organization.plants pl ON pl.plant_id = pps.plant_id
        WHERE {pps_w}
        """,
        pps_p,
    ).iloc[0]

    kpis = [
        evaluate_kpi("total_skus", "Active SKU Catalog", int(sku_summary["total_skus"]), fmt_number(int(sku_summary["total_skus"])),
                     None, "SKUs", True, source_tables=("product.products",)),
        evaluate_kpi("make_skus", "Manufactured Assemblies", int(sku_summary["make_skus"]), fmt_number(int(sku_summary["make_skus"])),
                     None, "SKUs", True, source_tables=("product.products",)),
        evaluate_kpi("buy_skus", "Purchased Components", int(sku_summary["buy_skus"]), fmt_number(int(sku_summary["buy_skus"])),
                     None, "SKUs", True, source_tables=("product.products",)),
        evaluate_kpi("released_boms", "Released BOMs", int(bom_df["bom_count"] or 0), fmt_number(int(bom_df["bom_count"] or 0)),
                     None, "BOMs", True, source_tables=("product.bills_of_materials",)),
        evaluate_kpi("avg_scrap", "Avg BOM Scrap Allowance", float(bom_df["avg_scrap_pct"] or 0), fmt_pct(float(bom_df["avg_scrap_pct"] or 0)),
                     None, "%", False, source_tables=("product.bom_components",)),
        evaluate_kpi("avg_lt", "Avg MRP Lead Time", float(mrp_df["avg_lt"] or 0), f"{float(mrp_df['avg_lt'] or 0):.1f} days",
                     None, "Days", False, source_tables=("product.product_plant_settings",)),
        evaluate_kpi("safety_stock", "Total Safety Stock Target", float(mrp_df["total_safety_stock"] or 0), fmt_number(float(mrp_df["total_safety_stock"] or 0)),
                     None, "Units", True, source_tables=("product.product_plant_settings",)),
    ]

    cat_df = run_query(
        f"""
        SELECT pc.category_name,
               COUNT(*) AS sku_count,
               SUM(CASE WHEN p.make_or_buy='Make' THEN 1 ELSE 0 END) AS make_count,
               SUM(CASE WHEN p.make_or_buy='Buy' THEN 1 ELSE 0 END) AS buy_count
        FROM product.products p
        JOIN product.product_categories pc ON pc.category_id = p.category_id
        WHERE {pw}
        GROUP BY 1 ORDER BY 2 DESC LIMIT 20
        """,
        pp,
    )

    # Top revenue & consumption products under active filter
    sw_d, sp_d = build_where_clauses(filters, date_col="si.invoice_date", entity_col="si.legal_entity_id", category_col="p.category_id", prefix="ps")
    top_rev_df = run_query(
        f"""
        SELECT p.product_code, p.product_name, pc.category_name,
               SUM(sil.invoiced_quantity) AS units_billed,
               SUM(sil.line_amount) AS revenue_usd
        FROM sales.sales_invoice_lines sil
        JOIN sales.sales_invoices si ON si.sales_invoice_id = sil.sales_invoice_id
        JOIN product.products p ON p.product_id = sil.product_id
        JOIN product.product_categories pc ON pc.category_id = p.category_id
        WHERE {sw_d}
        GROUP BY 1, 2, 3 ORDER BY 5 DESC LIMIT 15
        """,
        sp_d,
    )

    sku_base = f"""
        SELECT p.product_code, p.product_name, pc.category_name, pf.family_name,
               p.product_type, p.make_or_buy, p.lot_controlled,
               COALESCE(c.avg_unit_cost, 0) AS avg_unit_cost
        FROM product.products p
        JOIN product.product_categories pc ON pc.category_id = p.category_id
        LEFT JOIN product.product_families pf ON pf.family_id = p.family_id
        LEFT JOIN analytics.mv_product_unit_cost c ON c.product_id = p.product_id
        WHERE {pw}
    """
    sku_table, sku_total = run_paginated_query(sku_base, "product_code ASC", pp, page=sku_page, page_size=page_size)
    anomalies = detect_series_anomalies(top_rev_df, "product_code", "revenue_usd", "Top SKU Revenue (USD)", z_threshold=2.0, higher_is_bad=False)

    return {
        "kpis": kpis,
        "by_category": cat_df,
        "top_revenue_products": top_rev_df,
        "bom_stats": {
            "released_revisions": released_revs,
            "required_lines": int(bom_df["req_lines"] or 0),
            "optional_lines": int(bom_df["opt_lines"] or 0),
        },
        "sku_page": sku_table,
        "sku_total": sku_total,
        "anomalies": anomalies,
    }
