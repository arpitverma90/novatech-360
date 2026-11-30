"""Workspace 9: Finance (GL Trial Balance, Budgets, AR/AP Settlement, Expenses, Banking & Financial Analyst)."""

from __future__ import annotations

import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from ai.ai_context_builder import build_domain_context
from analytics.sales_fin import get_finance_data
from app_core.components import (
    render_ai_panel,
    render_anomalies_box,
    render_financial_table,
    render_kpi_row,
    render_pagination_controls,
)
from app_core.filters import GlobalFilters
from app_core.theme import ThemeTokens, style_plotly_figure


@st.cache_data(ttl=600, show_spinner=False)
def _load_fin_cached(cache_key: tuple, filters: GlobalFilters, page: int):
    return get_finance_data(filters, gl_page=page, page_size=20)


def render_finance(filters: GlobalFilters, theme: ThemeTokens) -> None:
    page = int(st.session_state.get("fin_ar_page", 1))
    data = _load_fin_cached(filters.to_cache_key(), filters, page)

    st.subheader("Finance, Treasury & General Ledger")
    st.caption("GL recognized revenue & expenses, approved budget baselines, AR/AP subledgers, settlement velocity, and bank reconciliation.")

    render_kpi_row(data["kpis"], highlight_keys={"gl_rev", "ar_open", "ar_coll_pct"}, cols_per_row=4)

    extra = data["extra"]
    f1, f2, f3, f4 = st.columns(4)
    f1.metric("AR Settlement Lag", f"{extra['ar_lag_days']:.2f} days", "vs 30.0d terms")
    f2.metric("AP Settlement Lag", f"{extra['ap_lag_days']:.2f} days", "vs 30.0d terms")
    f3.metric("Bank Inflows (Credits)", f"${extra['bank_credits']:,.0f}")
    f4.metric("Bank Outflows (Debits)", f"${extra['bank_debits']:,.0f}")

    c1, c2 = st.columns([1.35, 1.0])
    with c1:
        tr = data["trend"]
        fig = go.Figure()
        if not tr.empty:
            fig.add_trace(go.Bar(x=tr["period"], y=tr["gl_revenue"], name="GL Revenue", marker_color=theme.chart_palette[0]))
            fig.add_trace(go.Bar(x=tr["period"], y=tr["ap_bills_posted"], name="AP Bills Posted", marker_color=theme.chart_palette[1]))
            fig.add_trace(go.Scatter(x=tr["period"], y=tr["gl_expense"], name="Operating & Depr. Expense", line=dict(color=theme.accent_gold, width=2.5)))
        fig.update_layout(barmode="group", yaxis=dict(title="USD"))
        style_plotly_figure(fig, theme, title="GL Revenue, AP Bills Posted & Operating/Depreciation Expense", height=360)
        st.plotly_chart(fig, use_container_width=True)

    with c2:
        exp = data["expenses_by_category"]
        fig2 = px.bar(exp, x="expense_category", y="amount_usd", color="expense_category",
                      color_discrete_sequence=list(theme.chart_palette))
        fig2.update_layout(showlegend=False, xaxis=dict(title="Expense Category"), yaxis=dict(title="Amount (USD)"))
        style_plotly_figure(fig2, theme, title="Paid Operating Expenses by Category", height=360)
        st.plotly_chart(fig2, use_container_width=True)

    c3, c4 = st.columns([1.3, 1.0])
    with c3:
        render_financial_table(
            data["trial_balance"],
            title="General Ledger Trial Balance Summary (By Account Type)",
            currency_cols={"total_debit", "total_credit", "net_balance"},
        )
    with c4:
        render_financial_table(
            data["budget_by_year"],
            title="Approved Annual Budgets (Overlapping Fiscal Years)",
            currency_cols={"approved_budget"},
        )

    render_anomalies_box(data["anomalies"], title="GL Revenue Period Outliers")

    st.markdown('<div class="section-title">Open / Partially Settled Customer Invoices (Paginated AR Collections Queue)</div>', unsafe_allow_html=True)
    new_page = render_pagination_controls("fin_ar_page", data["open_ar_total"], page_size=20)
    if new_page == page:
        render_financial_table(data["open_ar_page"], title="", currency_cols={"invoice_amount", "open_amount"})

    ctx = build_domain_context("Finance", "Financial Intelligence Analyst", filters, data, data["anomalies"])
    render_ai_panel("Finance", ctx, filters, theme)
