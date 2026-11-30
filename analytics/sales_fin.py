"""Deterministic analytics for Sales and Finance workspaces."""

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


def _sales_period_metrics(filters: GlobalFilters, use_prior: bool = False) -> dict[str, float]:
    sw, sp = mv_where(filters, "s", has_plant=False, use_prior=use_prior, prefix="sp")
    r = run_query(
        f"""
        SELECT COALESCE(SUM(order_count), 0) AS orders,
               COALESCE(SUM(ordered_qty), 0) AS ordered_qty,
               COALESCE(SUM(ordered_net_amount), 0) AS order_val,
               COALESCE(SUM(shipped_qty), 0) AS shipped_qty,
               COALESCE(SUM(shipped_amount), 0) AS shipped_val,
               COALESCE(SUM(invoiced_qty), 0) AS invoiced_qty,
               COALESCE(SUM(invoiced_amount), 0) AS invoiced_val
        FROM analytics.mv_sales_monthly s
        WHERE {sw}
        """,
        sp,
    ).iloc[0]
    ord_q = float(r["ordered_qty"])
    shp_q = float(r["shipped_qty"])
    inv_q = float(r["invoiced_qty"])
    return {
        "orders": float(r["orders"]),
        "order_val": float(r["order_val"]),
        "shipped_val": float(r["shipped_val"]),
        "invoiced_val": float(r["invoiced_val"]),
        "ordered_qty": ord_q,
        "shipped_qty": shp_q,
        "invoiced_qty": inv_q,
        "fill_rate_pct": safe_div(shp_q, ord_q) * 100.0,
        "billing_coverage_pct": safe_div(inv_q, shp_q) * 100.0,
        "unbilled_units": shp_q - inv_q,
        "unbilled_val": float(r["shipped_val"]) - float(r["invoiced_val"]),
    }


def get_sales_data(filters: GlobalFilters, cust_page: int = 1, page_size: int = 20) -> dict[str, Any]:
    """Sales orders, shipments, unbilled gap, customer segments, dealer targets, and returns."""
    curr = _sales_period_metrics(filters, False)
    prior = _sales_period_metrics(filters, True) if filters.comparison_mode != "None" else {}

    sh_w, sh_p = build_where_clauses(filters, date_col="sh.shipment_date", entity_col="sh.legal_entity_id", prefix="shd")
    otd_row = run_query(
        f"""
        SELECT COUNT(*) AS total_ship,
               SUM(CASE WHEN sh.actual_delivery_date <= sh.expected_delivery_date THEN 1 ELSE 0 END) AS on_time,
               ROUND(AVG(sh.actual_delivery_date - sh.expected_delivery_date), 2) AS avg_lead_delta
        FROM sales.shipments sh
        WHERE {sh_w}
        """,
        sh_p,
    ).iloc[0]
    otd_pct = safe_div(float(otd_row["on_time"] or 0), float(otd_row["total_ship"] or 0)) * 100.0

    sr_w, sr_p = build_where_clauses(filters, date_col="sr.return_date", entity_col="so.legal_entity_id", category_col="pr.category_id", prefix="sret")
    ret_df = run_query(
        f"""
        SELECT sr.return_reason, COUNT(DISTINCT sr.sales_return_id) AS returns,
               COALESCE(SUM(srl.returned_quantity), 0) AS returned_qty,
               COALESCE(SUM(srl.returned_quantity * COALESCE(srl.unit_credit_amount, 0)), 0) AS credit_value
        FROM sales.sales_returns sr
        JOIN sales.sales_return_lines srl ON srl.sales_return_id = sr.sales_return_id
        JOIN product.products pr ON pr.product_id = srl.product_id
        LEFT JOIN sales.sales_orders so ON so.sales_order_id = sr.sales_order_id
        WHERE {sr_w}
        GROUP BY 1 ORDER BY credit_value DESC
        """,
        sr_p,
    )
    ret_val = float(ret_df["credit_value"].sum()) if not ret_df.empty else 0.0

    kpis = [
        evaluate_kpi("order_val", "Order Intake Value", curr["order_val"], fmt_currency(curr["order_val"]),
                     prior.get("order_val"), "USD", True, source_tables=("sales.sales_orders",)),
        evaluate_kpi("invoiced_val", "Invoiced Sales Revenue", curr["invoiced_val"], fmt_currency(curr["invoiced_val"]),
                     prior.get("invoiced_val"), "USD", True, source_tables=("sales.sales_invoices",)),
        evaluate_kpi("fill_rate", "Order Fill Rate", curr["fill_rate_pct"], fmt_pct(curr["fill_rate_pct"]),
                     prior.get("fill_rate_pct"), "%", True, warn_threshold=98.0, bad_threshold=95.0,
                     source_tables=("sales.shipments", "sales.sales_order_lines")),
        evaluate_kpi("bill_cov", "Shipment Billing Coverage", curr["billing_coverage_pct"], fmt_pct(curr["billing_coverage_pct"]),
                     prior.get("billing_coverage_pct"), "%", True, warn_threshold=85.0, bad_threshold=75.0,
                     source_tables=("sales.shipment_lines", "sales.sales_invoice_lines")),
        evaluate_kpi("unbilled_val", "Unbilled Shipments Value", curr["unbilled_val"], fmt_currency(curr["unbilled_val"]),
                     prior.get("unbilled_val"), "USD", False, source_tables=("sales.shipment_lines", "sales.sales_invoice_lines")),
        evaluate_kpi("otd_pct", "On-Time Delivery Rate", otd_pct, fmt_pct(otd_pct),
                     None, "%", True, warn_threshold=95.0, bad_threshold=90.0, source_tables=("sales.shipments",)),
        evaluate_kpi("ret_val", "Sales Returns Credit Value", ret_val, fmt_currency(ret_val),
                     None, "USD", False, source_tables=("sales.sales_returns", "sales.sales_return_lines")),
    ]

    sw, sp = mv_where(filters, "s", has_plant=False, prefix="st")
    bucket = period_bucket_sql("s.month_start", filters.granularity)
    trend_df = run_query(
        f"""
        SELECT {bucket} AS period,
               SUM(ordered_net_amount) AS order_intake,
               SUM(shipped_amount) AS shipped_value,
               SUM(invoiced_amount) AS invoiced_revenue
        FROM analytics.mv_sales_monthly s
        WHERE {sw}
        GROUP BY 1 ORDER BY 1
        """,
        sp,
    )

    seg_df = run_query(
        f"""
        SELECT s.customer_type,
               SUM(s.order_count) AS orders,
               SUM(s.ordered_net_amount) AS order_value,
               SUM(s.shipped_amount) AS shipped_value,
               SUM(s.invoiced_amount) AS invoiced_revenue,
               ROUND(SUM(s.invoiced_qty)*100.0/NULLIF(SUM(s.shipped_qty),0), 2) AS billed_pct
        FROM analytics.mv_sales_monthly s
        WHERE {sw}
        GROUP BY 1 ORDER BY invoiced_revenue DESC
        """,
        sp,
    )

    # Dealer performance vs targets (note targets exist 2022-2025)
    dt_w, dt_p = build_where_clauses(filters, date_col="dt.target_period_start", category_col="pr.category_id", prefix="dt")
    dealer_df = run_query(
        f"""
        SELECT d.dealer_tier,
               COUNT(DISTINCT d.dealer_id) AS dealers,
               COALESCE(SUM(dt.target_revenue), 0) AS target_revenue
        FROM sales.dealer_targets dt
        JOIN sales.dealers d ON d.dealer_id = dt.dealer_id
        LEFT JOIN product.products pr ON pr.product_id = dt.product_id
        WHERE {dt_w}
        GROUP BY 1 ORDER BY target_revenue DESC
        """,
        dt_p,
    )

    cust_w, cust_p = build_where_clauses(filters, date_col="si.invoice_date", entity_col="si.legal_entity_id", prefix="scu")
    cust_base = f"""
        SELECT c.customer_code, c.customer_name, c.customer_type, co.country_name,
               COUNT(DISTINCT si.sales_invoice_id) AS invoices,
               ROUND(SUM(si.subtotal_amount), 2) AS invoiced_revenue_usd,
               ROUND(SUM(ci.open_amount), 2) AS open_ar_usd
        FROM sales.sales_invoices si
        JOIN sales.customers c ON c.customer_id = si.customer_id
        JOIN master_data.countries co ON co.country_id = c.country_id
        LEFT JOIN finance.customer_invoices ci ON ci.sales_invoice_id = si.sales_invoice_id
        WHERE {cust_w}
        GROUP BY c.customer_code, c.customer_name, c.customer_type, co.country_name
    """
    cust_df, cust_total = run_paginated_query(cust_base, "invoiced_revenue_usd DESC", cust_p, page=cust_page, page_size=page_size)
    anomalies = detect_series_anomalies(trend_df, "period", "invoiced_revenue", "Period Invoiced Revenue", z_threshold=2.0, higher_is_bad=False)

    return {
        "kpis": kpis,
        "trend": trend_df,
        "by_segment": seg_df,
        "returns_by_reason": ret_df,
        "dealer_targets": dealer_df,
        "customer_page": cust_df,
        "customer_total": cust_total,
        "anomalies": anomalies,
        "extra": {"unbilled_units": curr["unbilled_units"], "avg_delivery_delta_days": float(otd_row["avg_lead_delta"] or 0)},
    }


def _fin_period_metrics(filters: GlobalFilters, use_prior: bool = False) -> dict[str, float]:
    gw, gp = mv_where(filters, "g", has_category=False, use_prior=use_prior, prefix="fp")
    gl_df = run_query(
        f"""
        SELECT account_type,
               COALESCE(SUM(debit_amount), 0) AS deb,
               COALESCE(SUM(credit_amount), 0) AS cred
        FROM analytics.mv_gl_monthly g
        WHERE {gw}
        GROUP BY 1
        """,
        gp,
    )
    by_type = {r["account_type"]: (float(r["deb"]), float(r["cred"])) for _, r in gl_df.iterrows()}
    rev = by_type.get("Revenue", (0.0, 0.0))[1] - by_type.get("Revenue", (0.0, 0.0))[0]
    exp = by_type.get("Expense", (0.0, 0.0))[0] - by_type.get("Expense", (0.0, 0.0))[1]

    ar_w, ar_p = build_where_clauses(filters, date_col="invoice_date", entity_col="legal_entity_id", use_prior_period=use_prior, prefix="far")
    ar = run_query(
        f"SELECT COALESCE(SUM(invoice_amount),0) billed, COALESCE(SUM(open_amount),0) open_amt FROM finance.customer_invoices WHERE {ar_w}",
        ar_p,
    ).iloc[0]

    ap_w, ap_p = build_where_clauses(filters, date_col="bill_date", entity_col="legal_entity_id", use_prior_period=use_prior, prefix="fap")
    ap = run_query(
        f"SELECT COALESCE(SUM(bill_amount),0) billed, COALESCE(SUM(open_amount),0) open_amt FROM finance.supplier_bills WHERE {ap_w}",
        ap_p,
    ).iloc[0]

    ar_billed = float(ar["billed"])
    ar_open = float(ar["open_amt"])
    ap_billed = float(ap["billed"])
    ap_open = float(ap["open_amt"])
    return {
        "gl_revenue": rev,
        "gl_expense": exp,
        "ar_billed": ar_billed,
        "ar_open": ar_open,
        "ar_collected": ar_billed - ar_open,
        "ar_collection_pct": safe_div(ar_billed - ar_open, ar_billed) * 100.0,
        "ap_billed": ap_billed,
        "ap_open": ap_open,
        "ap_settled_pct": safe_div(ap_billed - ap_open, ap_billed) * 100.0,
    }


def get_finance_data(filters: GlobalFilters, gl_page: int = 1, page_size: int = 20) -> dict[str, Any]:
    """Finance GL, Approved Budget vs Expense, AR/AP settlement, Depreciation, Expenses & Bank Rec."""
    curr = _fin_period_metrics(filters, False)
    prior = _fin_period_metrics(filters, True) if filters.comparison_mode != "None" else {}

    # Approved budget for overlapping fiscal years
    s_yr, e_yr = filters.start_date.year, filters.end_date.year
    ent_w, ent_p = build_where_clauses(filters, entity_col="b.legal_entity_id", prefix="fb")
    ent_p["s_yr"] = s_yr
    ent_p["e_yr"] = e_yr
    bud_df = run_query(
        f"""
        SELECT fp.fiscal_year, COALESCE(SUM(bl.budget_amount), 0) AS approved_budget
        FROM finance.budget_lines bl
        JOIN finance.budgets b ON b.budget_id = bl.budget_id
        JOIN finance.fiscal_periods fp ON fp.fiscal_period_id = bl.fiscal_period_id
        WHERE b.budget_status = 'Approved' AND fp.fiscal_year BETWEEN :s_yr AND :e_yr AND {ent_w}
        GROUP BY 1 ORDER BY 1
        """,
        ent_p,
    )
    total_budget = float(bud_df["approved_budget"].sum()) if not bud_df.empty else 0.0

    # AR & AP payment lag days
    ar_lag_w, ar_lag_p = build_where_clauses(filters, date_col="ci.invoice_date", entity_col="ci.legal_entity_id", prefix="arl")
    ar_lag = float(
        run_query(
            f"""
            SELECT COALESCE(AVG(ra.allocation_date - ci.invoice_date), 0) AS d
            FROM finance.receipt_allocations ra
            JOIN finance.customer_invoices ci ON ci.ar_invoice_id = ra.ar_invoice_id
            WHERE {ar_lag_w}
            """,
            ar_lag_p,
        ).iloc[0]["d"]
    )
    ap_lag_w, ap_lag_p = build_where_clauses(filters, date_col="sb.bill_date", entity_col="sb.legal_entity_id", prefix="apl")
    ap_lag = float(
        run_query(
            f"""
            SELECT COALESCE(AVG(pa.allocation_date - sb.bill_date), 0) AS d
            FROM finance.supplier_payment_allocations pa
            JOIN finance.supplier_bills sb ON sb.ap_bill_id = pa.ap_bill_id
            WHERE {ap_lag_w}
            """,
            ap_lag_p,
        ).iloc[0]["d"]
    )

    # Bank reconciliation status
    bk_w, bk_p = build_where_clauses(filters, date_col="bt.transaction_date", entity_col="ba.legal_entity_id", prefix="bk")
    bk_row = run_query(
        f"""
        SELECT COUNT(*) AS total_txns,
               SUM(CASE WHEN bt.matched_status = 'Matched' THEN 1 ELSE 0 END) AS matched_txns,
               COALESCE(SUM(bt.credit_amount), 0) AS credits,
               COALESCE(SUM(bt.debit_amount), 0) AS debits
        FROM finance.bank_transactions bt
        JOIN finance.bank_accounts ba ON ba.bank_account_id = bt.bank_account_id
        WHERE {bk_w}
        """,
        bk_p,
    ).iloc[0]
    bank_rec_pct = safe_div(float(bk_row["matched_txns"] or 0), float(bk_row["total_txns"] or 0)) * 100.0

    kpis = [
        evaluate_kpi("gl_rev", "GL Recognized Revenue", curr["gl_revenue"], fmt_currency(curr["gl_revenue"]),
                     prior.get("gl_revenue"), "USD", True, source_tables=("finance.journal_lines", "finance.chart_of_accounts")),
        evaluate_kpi("gl_exp", "GL Operating & Depr. Expense", curr["gl_expense"], fmt_currency(curr["gl_expense"]),
                     prior.get("gl_expense"), "USD", False, source_tables=("finance.journal_lines", "finance.chart_of_accounts")),
        evaluate_kpi("approved_bud", "Approved FY Budget", total_budget, fmt_currency(total_budget),
                     None, "USD", True, source_tables=("finance.budgets", "finance.budget_lines")),
        evaluate_kpi("ar_open", "Open AR Balance", curr["ar_open"], fmt_currency(curr["ar_open"]),
                     prior.get("ar_open"), "USD", False, source_tables=("finance.customer_invoices",)),
        evaluate_kpi("ar_coll_pct", "AR Collection Rate", curr["ar_collection_pct"], fmt_pct(curr["ar_collection_pct"]),
                     prior.get("ar_collection_pct"), "%", True, warn_threshold=95.0, bad_threshold=90.0,
                     source_tables=("finance.customer_invoices",)),
        evaluate_kpi("ap_open", "Open AP Balance", curr["ap_open"], fmt_currency(curr["ap_open"]),
                     prior.get("ap_open"), "USD", True, source_tables=("finance.supplier_bills",)),
        evaluate_kpi("ar_lag", "Avg AR Settlement Days", ar_lag, f"{ar_lag:.1f} days",
                     None, "Days", False, source_tables=("finance.receipt_allocations", "finance.customer_invoices")),
        evaluate_kpi("bank_rec", "Bank Reconciliation Rate", bank_rec_pct, fmt_pct(bank_rec_pct),
                     None, "%", True, warn_threshold=25.0, bad_threshold=10.0,
                     source_tables=("finance.bank_transactions",)),
    ]

    gw, gp = mv_where(filters, "g", has_category=False, prefix="gt")
    bucket = period_bucket_sql("g.month_start", filters.granularity)
    trend_df = run_query(
        f"""
        SELECT {bucket} AS period,
               SUM(CASE WHEN account_type='Revenue' THEN credit_amount - debit_amount ELSE 0 END) AS gl_revenue,
               SUM(CASE WHEN account_type='Expense' THEN debit_amount - credit_amount ELSE 0 END) AS gl_expense,
               SUM(CASE WHEN journal_source='AP bill' THEN debit_amount ELSE 0 END) AS ap_bills_posted
        FROM analytics.mv_gl_monthly g
        WHERE {gw}
        GROUP BY 1 ORDER BY 1
        """,
        gp,
    )

    tb_df = run_query(
        f"""
        SELECT account_type,
               SUM(debit_amount) AS total_debit,
               SUM(credit_amount) AS total_credit,
               SUM(debit_amount - credit_amount) AS net_balance
        FROM analytics.mv_gl_monthly g
        WHERE {gw}
        GROUP BY 1 ORDER BY 1
        """,
        gp,
    )

    exp_w, exp_p = build_where_clauses(filters, date_col="e.expense_date", entity_col="e.legal_entity_id", prefix="fex")
    exp_df = run_query(
        f"""
        SELECT e.expense_category, COUNT(*) AS vouchers, SUM(e.expense_amount) AS amount_usd
        FROM finance.expenses e
        WHERE {exp_w}
        GROUP BY 1 ORDER BY amount_usd DESC
        """,
        exp_p,
    )

    # Paginated open AR / Partial invoices for collections actioning
    ar_w, ar_p = build_where_clauses(filters, date_col="ci.invoice_date", entity_col="ci.legal_entity_id", prefix="faro")
    ar_base = f"""
        SELECT ci.invoice_number, le.entity_name, c.customer_name, ci.invoice_date, ci.due_date,
               ci.invoice_amount, ci.open_amount, ci.ar_status
        FROM finance.customer_invoices ci
        JOIN organization.legal_entities le ON le.legal_entity_id = ci.legal_entity_id
        JOIN sales.customers c ON c.customer_id = ci.customer_id
        WHERE ci.open_amount > 0 AND {ar_w}
    """
    ar_df, ar_total = run_paginated_query(ar_base, "open_amount DESC, invoice_date ASC", ar_p, page=gl_page, page_size=page_size)
    anomalies = detect_series_anomalies(trend_df, "period", "gl_revenue", "Period GL Revenue", z_threshold=2.0, higher_is_bad=False)

    return {
        "kpis": kpis,
        "trend": trend_df,
        "trial_balance": tb_df,
        "expenses_by_category": exp_df,
        "budget_by_year": bud_df,
        "open_ar_page": ar_df,
        "open_ar_total": ar_total,
        "anomalies": anomalies,
        "extra": {
            "ap_lag_days": ap_lag,
            "ar_lag_days": ar_lag,
            "bank_credits": float(bk_row["credits"]),
            "bank_debits": float(bk_row["debits"]),
        },
    }
