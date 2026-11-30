"""Deterministic analytics for Procurement and Inventory workspaces."""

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


def _proc_period_metrics(filters: GlobalFilters, use_prior: bool = False) -> dict[str, float]:
    pw, pp = mv_where(filters, "p", use_prior=use_prior, prefix="prp")
    df = run_query(
        f"""
        SELECT COALESCE(SUM(po_count), 0) AS po_count,
               COALESCE(SUM(ordered_qty), 0) AS ordered_qty,
               COALESCE(SUM(ordered_net_spend), 0) AS spend,
               COALESCE(SUM(received_qty), 0) AS rec_qty,
               COALESCE(SUM(accepted_qty), 0) AS acc_qty,
               COALESCE(SUM(rejected_qty), 0) AS rej_qty,
               COALESCE(SUM(invoiced_qty), 0) AS inv_qty,
               COALESCE(SUM(invoiced_net_amount), 0) AS inv_amt,
               COALESCE(SUM(late_lines), 0) AS late_lines,
               COALESCE(SUM(po_line_count), 0) AS line_count
        FROM analytics.mv_procurement_monthly p
        WHERE {pw}
        """,
        pp,
    ).iloc[0]
    ord_q = float(df["ordered_qty"])
    rec_q = float(df["rec_qty"])
    rej_q = float(df["rej_qty"])
    lines = float(df["line_count"])
    late = float(df["late_lines"])
    return {
        "po_count": float(df["po_count"]),
        "spend": float(df["spend"]),
        "ordered_qty": ord_q,
        "received_qty": rec_q,
        "rejected_qty": rej_q,
        "invoiced_amt": float(df["inv_amt"]),
        "receipt_completion_pct": safe_div(rec_q, ord_q) * 100.0,
        "gr_reject_pct": safe_div(rej_q, rec_q) * 100.0,
        "on_time_pct": safe_div(lines - late, lines) * 100.0,
    }


def get_procurement_data(filters: GlobalFilters, po_page: int = 1, page_size: int = 20) -> dict[str, Any]:
    """Procurement, supplier risk, performance, PPV, and goods receipt analytics."""
    curr = _proc_period_metrics(filters, False)
    prior = _proc_period_metrics(filters, True) if filters.comparison_mode != "None" else {}

    pw, pp = mv_where(filters, "p", prefix="pm")
    bucket = period_bucket_sql("p.month_start", filters.granularity)
    trend_df = run_query(
        f"""
        SELECT {bucket} AS period,
               SUM(ordered_net_spend) AS spend,
               SUM(invoiced_net_amount) AS invoiced_amount,
               SUM(received_qty) AS received_qty,
               SUM(rejected_qty) AS rejected_qty
        FROM analytics.mv_procurement_monthly p
        WHERE {pw}
        GROUP BY 1 ORDER BY 1
        """,
        pp,
    )
    trend_df["gr_reject_pct"] = trend_df.apply(lambda r: safe_div(r["rejected_qty"], r["received_qty"]) * 100.0, axis=1)

    sup_df = run_query(
        f"""
        SELECT s.supplier_id, s.supplier_code, s.supplier_name, s.risk_rating,
               c.country_name,
               SUM(p.po_count) AS po_count,
               SUM(p.ordered_net_spend) AS spend_usd,
               SUM(p.received_qty) AS received_qty,
               SUM(p.rejected_qty) AS rejected_qty,
               ROUND(SUM(p.rejected_qty)*100.0/NULLIF(SUM(p.received_qty),0), 3) AS reject_pct
        FROM analytics.mv_procurement_monthly p
        JOIN supplier.suppliers s ON s.supplier_id = p.supplier_id
        JOIN master_data.countries c ON c.country_id = s.country_id
        WHERE {pw}
        GROUP BY 1, 2, 3, 4, 5
        ORDER BY spend_usd DESC
        """,
        pp,
    )
    top10_share = safe_div(float(sup_df.head(10)["spend_usd"].sum()), curr["spend"]) * 100.0 if not sup_df.empty else 0.0

    # Purchase Price Variance (PO price vs Catalogue quote, and Invoice price vs PO price)
    ppv_w, ppv_p = build_where_clauses(
        filters, date_col="po.order_date", entity_col="po.legal_entity_id", plant_col="po.plant_id", category_col="pr.category_id", prefix="ppv"
    )
    ppv_df = run_query(
        f"""
        SELECT COALESCE(SUM((pol.unit_price - COALESCE(sp.last_quoted_price, pol.unit_price)) * pol.ordered_quantity), 0) AS quote_ppv,
               COUNT(CASE WHEN ABS(pol.unit_price - COALESCE(sp.last_quoted_price, pol.unit_price)) > 0.01 THEN 1 END) AS ppv_exceptions
        FROM procurement.purchase_order_lines pol
        JOIN procurement.purchase_orders po ON po.purchase_order_id = pol.purchase_order_id
        JOIN product.products pr ON pr.product_id = pol.product_id
        LEFT JOIN supplier.supplier_products sp ON sp.supplier_product_id = pol.supplier_product_id
        WHERE {ppv_w}
        """,
        ppv_p,
    ).iloc[0]

    # Supplier Performance & Risk summary
    rev_w, rev_p = build_where_clauses(filters, date_col="review_period_end", plant_col="plant_id", prefix="srev")
    perf_df = run_query(
        f"""
        SELECT ROUND(AVG(overall_score), 2) AS avg_overall,
               ROUND(AVG(quality_score), 2) AS avg_quality,
               ROUND(AVG(delivery_score), 2) AS avg_delivery,
               ROUND(AVG(cost_score), 2) AS avg_cost
        FROM supplier.supplier_performance_reviews
        WHERE {rev_w}
        """,
        rev_p,
    ).iloc[0]

    risk_df = run_query(
        """
        SELECT risk_rating, COUNT(*) AS suppliers
        FROM supplier.suppliers
        GROUP BY 1 ORDER BY 2 DESC
        """
    )

    ret_w, ret_p = build_where_clauses(filters, date_col="prh.return_date", entity_col="po.legal_entity_id", plant_col="po.plant_id", prefix="pret")
    ret_df = run_query(
        f"""
        SELECT prh.return_reason, COUNT(DISTINCT prh.purchase_return_id) AS returns,
               COALESCE(SUM(prl.return_quantity), 0) AS return_qty,
               COALESCE(SUM(prl.return_quantity * COALESCE(prl.estimated_unit_value, 0)), 0) AS return_value
        FROM procurement.purchase_returns prh
        JOIN procurement.purchase_return_lines prl ON prl.purchase_return_id = prh.purchase_return_id
        LEFT JOIN procurement.purchase_orders po ON po.purchase_order_id = prh.purchase_order_id
        WHERE {ret_w}
        GROUP BY 1 ORDER BY 4 DESC
        """,
        ret_p,
    )
    ret_val = float(ret_df["return_value"].sum()) if not ret_df.empty else 0.0

    kpis = [
        evaluate_kpi("po_spend", "PO Net Spend", curr["spend"], fmt_currency(curr["spend"]),
                     prior.get("spend"), "USD", False, source_tables=("procurement.purchase_orders", "procurement.purchase_order_lines")),
        evaluate_kpi("po_count", "Purchase Orders", curr["po_count"], fmt_number(curr["po_count"]),
                     prior.get("po_count"), "Orders", True, source_tables=("procurement.purchase_orders",)),
        evaluate_kpi("rec_comp", "Receipt Completion", curr["receipt_completion_pct"], fmt_pct(curr["receipt_completion_pct"]),
                     prior.get("receipt_completion_pct"), "%", True, warn_threshold=85.0, bad_threshold=70.0,
                     source_tables=("procurement.goods_receipt_lines",)),
        evaluate_kpi("on_time_rec", "On-Time Receipt Rate", curr["on_time_pct"], fmt_pct(curr["on_time_pct"]),
                     prior.get("on_time_pct"), "%", True, warn_threshold=95.0, bad_threshold=90.0,
                     source_tables=("procurement.goods_receipts", "procurement.purchase_orders")),
        evaluate_kpi("gr_reject", "GR Rejection Rate", curr["gr_reject_pct"], fmt_pct(curr["gr_reject_pct"]),
                     prior.get("gr_reject_pct"), "%", False, warn_threshold=0.15, bad_threshold=0.50,
                     source_tables=("procurement.goods_receipt_lines",)),
        evaluate_kpi("top10_dep", "Top-10 Supplier Share", top10_share, fmt_pct(top10_share),
                     None, "%", False, source_tables=("procurement.purchase_orders",)),
        evaluate_kpi("sup_score", "Avg Supplier Score", float(perf_df["avg_overall"] or 0), f"{float(perf_df['avg_overall'] or 0):.2f} / 100",
                     None, "Score", True, source_tables=("supplier.supplier_performance_reviews",)),
        evaluate_kpi("ret_val", "Purchase Returns Value", ret_val, fmt_currency(ret_val),
                     None, "USD", False, source_tables=("procurement.purchase_returns", "procurement.purchase_return_lines")),
    ]

    # Paginated PO exception / status register
    po_base = f"""
        SELECT po.po_number, po.order_date, po.expected_delivery_date, po.po_status,
               s.supplier_name, s.risk_rating, pl.plant_code,
               ROUND(SUM(pol.ordered_quantity * pol.unit_price * (1 - pol.discount_percentage/100.0)), 2) AS net_amount
        FROM procurement.purchase_orders po
        JOIN procurement.purchase_order_lines pol ON pol.purchase_order_id = po.purchase_order_id
        JOIN supplier.suppliers s ON s.supplier_id = po.supplier_id
        JOIN organization.plants pl ON pl.plant_id = po.plant_id
        JOIN product.products pr ON pr.product_id = pol.product_id
        WHERE {ppv_w}
        GROUP BY po.po_number, po.order_date, po.expected_delivery_date, po.po_status, s.supplier_name, s.risk_rating, pl.plant_code
    """
    po_df, po_total = run_paginated_query(po_base, "order_date DESC, po_number DESC", ppv_p, page=po_page, page_size=page_size)

    anomalies = detect_series_anomalies(sup_df.head(100), "supplier_name", "reject_pct", "Supplier GR Rejection Rate (%)", z_threshold=2.2)

    return {
        "kpis": kpis,
        "trend": trend_df,
        "top_suppliers": sup_df.head(20),
        "risk_mix": risk_df,
        "returns_by_reason": ret_df,
        "ppv": {"quote_ppv": float(ppv_df["quote_ppv"]), "exceptions": int(ppv_df["ppv_exceptions"])},
        "perf_scores": dict(perf_df),
        "po_page": po_df,
        "po_total": po_total,
        "anomalies": anomalies,
    }


def get_inventory_data(filters: GlobalFilters, bal_page: int = 1, page_size: int = 20) -> dict[str, Any]:
    """Inventory balances, 1.2M movement ledger trends, turnover, quarantine & cycle counts."""
    inv_w, inv_p = build_where_clauses(
        filters, entity_col="pl.legal_entity_id", plant_col="w.plant_id", category_col="pr.category_id", prefix="ib"
    )
    bal_summary = run_query(
        f"""
        SELECT COALESCE(SUM(ib.on_hand_quantity), 0) AS on_hand,
               COALESCE(SUM(ib.reserved_quantity), 0) AS reserved,
               COALESCE(SUM(ib.damaged_quantity), 0) AS damaged,
               COALESCE(SUM(ib.on_hand_quantity * COALESCE(c.avg_unit_cost, 0)), 0) AS est_value,
               COALESCE(SUM(CASE WHEN w.is_quarantine_warehouse THEN ib.on_hand_quantity ELSE 0 END), 0) AS quarantine_units,
               COALESCE(SUM(CASE WHEN w.is_quarantine_warehouse THEN ib.on_hand_quantity * COALESCE(c.avg_unit_cost, 0) ELSE 0 END), 0) AS quarantine_value
        FROM inventory.inventory_balances ib
        JOIN inventory.warehouses w ON w.warehouse_id = ib.warehouse_id
        JOIN organization.plants pl ON pl.plant_id = w.plant_id
        JOIN product.products pr ON pr.product_id = ib.product_id
        LEFT JOIN analytics.mv_product_unit_cost c ON c.product_id = ib.product_id
        WHERE {inv_w}
        """,
        inv_p,
    ).iloc[0]

    wh_df = run_query(
        f"""
        SELECT w.warehouse_type, COUNT(DISTINCT w.warehouse_id) AS warehouses,
               SUM(ib.on_hand_quantity) AS on_hand_units,
               SUM(ib.on_hand_quantity * COALESCE(c.avg_unit_cost, 0)) AS est_value_usd
        FROM inventory.inventory_balances ib
        JOIN inventory.warehouses w ON w.warehouse_id = ib.warehouse_id
        JOIN organization.plants pl ON pl.plant_id = w.plant_id
        JOIN product.products pr ON pr.product_id = ib.product_id
        LEFT JOIN analytics.mv_product_unit_cost c ON c.product_id = ib.product_id
        WHERE {inv_w}
        GROUP BY 1 ORDER BY est_value_usd DESC
        """,
        inv_p,
    )

    mw, mp = mv_where(filters, "m", prefix="im")
    bucket = period_bucket_sql("m.month_start", filters.granularity)
    txn_trend = run_query(
        f"""
        SELECT {bucket} AS period,
               SUM(CASE WHEN quantity_direction = 1 THEN total_quantity ELSE 0 END) AS inflows,
               SUM(CASE WHEN quantity_direction = -1 THEN total_quantity ELSE 0 END) AS outflows,
               SUM(signed_quantity) AS net_change,
               SUM(CASE WHEN transaction_type IN ('Component issue','Customer shipment') THEN gross_value ELSE 0 END) AS issue_value
        FROM analytics.mv_inventory_monthly m
        WHERE {mw}
        GROUP BY 1 ORDER BY 1
        """,
        mp,
    )
    txn_by_type = run_query(
        f"""
        SELECT transaction_type,
               SUM(txn_count) AS txn_count,
               SUM(total_quantity) AS total_units,
               SUM(gross_value) AS total_value
        FROM analytics.mv_inventory_monthly m
        WHERE {mw}
        GROUP BY 1 ORDER BY total_value DESC
        """,
        mp,
    )

    # Cycle count accuracy & stock adjustments
    cc_w, cc_p = build_where_clauses(filters, date_col="cch.planned_count_date", entity_col="pl.legal_entity_id", plant_col="w.plant_id", category_col="pr.category_id", prefix="cc")
    cc_row = run_query(
        f"""
        SELECT COALESCE(SUM(ccl.system_quantity), 0) AS sys_qty,
               COALESCE(SUM(ABS(ccl.variance_quantity)), 0) AS abs_var,
               COUNT(CASE WHEN ccl.variance_quantity <> 0 THEN 1 END) AS var_lines,
               COUNT(*) AS total_lines
        FROM inventory.cycle_count_lines ccl
        JOIN inventory.cycle_count_headers cch ON cch.cycle_count_id = ccl.cycle_count_id
        JOIN inventory.warehouses w ON w.warehouse_id = cch.warehouse_id
        JOIN organization.plants pl ON pl.plant_id = w.plant_id
        JOIN product.products pr ON pr.product_id = ccl.product_id
        WHERE {cc_w}
        """,
        cc_p,
    ).iloc[0]

    on_hand = float(bal_summary["on_hand"])
    est_val = float(bal_summary["est_value"])
    q_units = float(bal_summary["quarantine_units"])
    q_pct = safe_div(q_units, on_hand) * 100.0
    total_issue_val = float(txn_trend["issue_value"].sum()) if not txn_trend.empty else 0.0
    ann_factor = 365.25 / max(1, filters.period_days)
    inv_turnover = safe_div(total_issue_val * ann_factor, est_val)
    dio = safe_div(365.25, inv_turnover) if inv_turnover > 0 else 0.0
    cc_acc = (1.0 - safe_div(float(cc_row["abs_var"]), float(cc_row["sys_qty"]))) * 100.0

    kpis = [
        evaluate_kpi("inv_val", "Closing Inventory Value", est_val, fmt_currency(est_val), None, "USD", False,
                     source_tables=("inventory.inventory_balances", "analytics.mv_product_unit_cost")),
        evaluate_kpi("on_hand", "Closing On-Hand Units", on_hand, fmt_number(on_hand), None, "Units", True,
                     source_tables=("inventory.inventory_balances",)),
        evaluate_kpi("quarantine", "Quarantine Stock Share", q_pct, fmt_pct(q_pct), None, "%", False,
                     warn_threshold=2.0, bad_threshold=4.0, source_tables=("inventory.inventory_balances", "inventory.warehouses")),
        evaluate_kpi("turnover", "Annualized Inventory Turnover", inv_turnover, f"{inv_turnover:.2f}x", None, "Turns/yr", True,
                     source_tables=("inventory.inventory_transactions", "inventory.inventory_balances")),
        evaluate_kpi("dio", "Days Inventory Outstanding (DIO)", dio, f"{dio:.1f} days", None, "Days", False,
                     source_tables=("inventory.inventory_transactions", "inventory.inventory_balances")),
        evaluate_kpi("cc_acc", "Cycle Count Accuracy", cc_acc, fmt_pct(cc_acc), None, "%", True,
                     warn_threshold=99.0, bad_threshold=97.0, source_tables=("inventory.cycle_count_lines",)),
    ]

    plant_inv = run_query(
        f"""
        SELECT pl.plant_code, pl.plant_name,
               SUM(ib.on_hand_quantity) AS on_hand_units,
               SUM(ib.on_hand_quantity * COALESCE(c.avg_unit_cost, 0)) AS est_value_usd,
               SUM(CASE WHEN w.is_quarantine_warehouse THEN ib.on_hand_quantity ELSE 0 END) AS quarantine_units
        FROM inventory.inventory_balances ib
        JOIN inventory.warehouses w ON w.warehouse_id = ib.warehouse_id
        JOIN organization.plants pl ON pl.plant_id = w.plant_id
        JOIN product.products pr ON pr.product_id = ib.product_id
        LEFT JOIN analytics.mv_product_unit_cost c ON c.product_id = ib.product_id
        WHERE {inv_w}
        GROUP BY 1, 2 ORDER BY est_value_usd DESC
        """,
        inv_p,
    )

    bal_base = f"""
        SELECT pr.product_code, pr.product_name, pc.category_name, w.warehouse_code, w.warehouse_type,
               SUM(ib.on_hand_quantity) AS on_hand_qty,
               ROUND(SUM(ib.on_hand_quantity * COALESCE(c.avg_unit_cost, 0)), 2) AS est_value_usd
        FROM inventory.inventory_balances ib
        JOIN inventory.warehouses w ON w.warehouse_id = ib.warehouse_id
        JOIN organization.plants pl ON pl.plant_id = w.plant_id
        JOIN product.products pr ON pr.product_id = ib.product_id
        JOIN product.product_categories pc ON pc.category_id = pr.category_id
        LEFT JOIN analytics.mv_product_unit_cost c ON c.product_id = ib.product_id
        WHERE {inv_w}
        GROUP BY pr.product_code, pr.product_name, pc.category_name, w.warehouse_code, w.warehouse_type
    """
    bal_df, bal_total = run_paginated_query(bal_base, "est_value_usd DESC", inv_p, page=bal_page, page_size=page_size)
    anomalies = detect_series_anomalies(plant_inv, "plant_code", "quarantine_units", "Plant Quarantine Stock (Units)", z_threshold=2.0)

    return {
        "kpis": kpis,
        "by_warehouse_type": wh_df,
        "trend": txn_trend,
        "by_txn_type": txn_by_type,
        "by_plant": plant_inv,
        "balance_page": bal_df,
        "balance_total": bal_total,
        "anomalies": anomalies,
        "extra": {"quarantine_value": float(bal_summary["quarantine_value"]), "dio": dio, "turnover": inv_turnover},
    }
