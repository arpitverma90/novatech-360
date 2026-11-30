"""Workspace 8: Sales (Orders, Fulfilment, Unbilled Shipment Gap, Segments, Returns & Sales Analyst)."""

from __future__ import annotations

import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from ai.ai_context_builder import build_domain_context
from analytics.sales_fin import get_sales_data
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
def _load_sales_cached(cache_key: tuple, filters: GlobalFilters, page: int):
    return get_sales_data(filters, cust_page=page, page_size=20)


def render_sales(filters: GlobalFilters, theme: ThemeTokens) -> None:
    page = int(st.session_state.get("sales_cust_page", 1))
    data = _load_sales_cached(filters.to_cache_key(), filters, page)

    st.subheader("Sales, Fulfilment & Commercial Performance")
    st.caption("Order intake, shipment execution, billing coverage gap, customer segments, dealer targets, and returns.")

    render_kpi_row(data["kpis"], highlight_keys={"invoiced_val", "bill_cov", "unbilled_val"}, cols_per_row=4)

    extra = data["extra"]
    s1, s2 = st.columns(2)
    s1.metric("Unbilled Shipped Volume", f"{extra['unbilled_units']:,.0f} units", help="Shipped quantity minus invoiced quantity")
    s2.metric("Avg Delivery Timing vs Expected", f"{extra['avg_delivery_delta_days']:+.2f} days")

    c1, c2 = st.columns([1.35, 1.0])
    with c1:
        tr = data["trend"]
        fig = go.Figure()
        if not tr.empty:
            fig.add_trace(go.Bar(x=tr["period"], y=tr["order_intake"], name="Order Intake", marker_color=theme.chart_palette[0]))
            fig.add_trace(go.Bar(x=tr["period"], y=tr["shipped_value"], name="Shipped Value", marker_color=theme.chart_palette[2]))
            fig.add_trace(go.Bar(x=tr["period"], y=tr["invoiced_revenue"], name="Invoiced Revenue", marker_color=theme.accent_gold))
        fig.update_layout(barmode="group", yaxis=dict(title="USD"))
        style_plotly_figure(fig, theme, title="Order Intake vs. Shipped Value vs. Invoiced Revenue", height=360)
        st.plotly_chart(fig, use_container_width=True)

    with c2:
        seg = data["by_segment"]
        fig2 = px.bar(seg, x="customer_type", y="invoiced_revenue", color="customer_type",
                      color_discrete_sequence=list(theme.chart_palette))
        fig2.update_layout(showlegend=False, xaxis=dict(title="Customer Segment"), yaxis=dict(title="Invoiced Revenue (USD)"))
        style_plotly_figure(fig2, theme, title="Invoiced Revenue by Customer Segment", height=360)
        st.plotly_chart(fig2, use_container_width=True)

    c3, c4 = st.columns([1.25, 1.0])
    with c3:
        render_financial_table(
            data["by_segment"],
            title="Segment Fulfilment & Billing Coverage",
            currency_cols={"order_value", "shipped_value", "invoiced_revenue"},
            pct_cols={"billed_pct"},
            int_cols={"orders"},
        )
    with c4:
        render_financial_table(
            data["returns_by_reason"],
            title="Sales Returns by Reason",
            currency_cols={"credit_value"},
            int_cols={"returns", "returned_qty"},
        )

    if not data["dealer_targets"].empty:
        render_financial_table(
            data["dealer_targets"],
            title="Dealer Revenue Targets by Tier (2022–2025 Available Targets)",
            currency_cols={"target_revenue"},
            int_cols={"dealers"},
        )

    render_anomalies_box(data["anomalies"], title="Period Revenue Anomaly Detection")

    st.markdown('<div class="section-title">Customer Revenue & Open AR Directory (Paginated)</div>', unsafe_allow_html=True)
    new_page = render_pagination_controls("sales_cust_page", data["customer_total"], page_size=20)
    if new_page == page:
        render_financial_table(data["customer_page"], title="", currency_cols={"invoiced_revenue_usd", "open_ar_usd"}, int_cols={"invoices"})

    ctx = build_domain_context("Sales", "Sales Intelligence Analyst", filters, data, data["anomalies"])
    render_ai_panel("Sales", ctx, filters, theme)
