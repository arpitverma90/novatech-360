"""Workspace 5: Inventory (Closing Valuation, 1.2M Movement Ledger, Quarantine, DIO & Inventory Analyst)."""

from __future__ import annotations

import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from ai.ai_context_builder import build_domain_context
from analytics.proc_inv import get_inventory_data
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
def _load_inv_cached(cache_key: tuple, filters: GlobalFilters, page: int):
    return get_inventory_data(filters, bal_page=page, page_size=20)


def render_inventory(filters: GlobalFilters, theme: ThemeTokens) -> None:
    page = int(st.session_state.get("inv_bal_page", 1))
    data = _load_inv_cached(filters.to_cache_key(), filters, page)

    st.subheader("Inventory & Warehouse Control")
    st.caption("Closing stock valuation (2026-12-31), 1.2M movement ledger inflows/outflows, quarantine exposure, DIO, and cycle count accuracy.")

    render_kpi_row(data["kpis"], highlight_keys={"inv_val", "dio", "quarantine"}, cols_per_row=3)

    c1, c2 = st.columns([1.35, 1.0])
    with c1:
        tr = data["trend"]
        fig = go.Figure()
        if not tr.empty:
            fig.add_trace(go.Bar(x=tr["period"], y=tr["inflows"], name="Stock Inflows (Units)", marker_color=theme.chart_palette[1]))
            fig.add_trace(go.Bar(x=tr["period"], y=tr["outflows"], name="Stock Outflows (Units)", marker_color=theme.chart_palette[3]))
            fig.add_trace(go.Scatter(x=tr["period"], y=tr["net_change"], name="Net Change", line=dict(color=theme.accent_gold, width=2.2)))
        fig.update_layout(barmode="group", yaxis=dict(title="Units"))
        style_plotly_figure(fig, theme, title="Inventory Movement Ledger (Inflows vs. Outflows)", height=360)
        st.plotly_chart(fig, use_container_width=True)

    with c2:
        wh = data["by_warehouse_type"]
        fig2 = px.bar(wh, x="warehouse_type", y="est_value_usd", color="warehouse_type",
                      color_discrete_sequence=list(theme.chart_palette))
        fig2.update_layout(showlegend=False, xaxis=dict(title="Warehouse Type"), yaxis=dict(title="Estimated Value (USD)"))
        style_plotly_figure(fig2, theme, title="Closing Inventory Value by Warehouse Type", height=360)
        st.plotly_chart(fig2, use_container_width=True)

    c3, c4 = st.columns(2)
    with c3:
        render_financial_table(
            data["by_txn_type"],
            title="Movement Volume & Value by Transaction Type",
            currency_cols={"total_value"},
            int_cols={"txn_count", "total_units"},
        )
    with c4:
        render_financial_table(
            data["by_plant"].head(15),
            title="Top 15 Plants by Closing Inventory Value",
            currency_cols={"est_value_usd"},
            int_cols={"on_hand_units", "quarantine_units"},
        )

    render_anomalies_box(data["anomalies"], title="Plant Quarantine Stock Outliers")

    st.markdown('<div class="section-title">Closing Inventory Balances by SKU & Warehouse (Paginated)</div>', unsafe_allow_html=True)
    new_page = render_pagination_controls("inv_bal_page", data["balance_total"], page_size=20)
    if new_page == page:
        render_financial_table(data["balance_page"], title="", currency_cols={"est_value_usd"}, int_cols={"on_hand_qty"})

    ctx = build_domain_context("Inventory", "Inventory Intelligence Analyst", filters, data, data["anomalies"])
    render_ai_panel("Inventory", ctx, filters, theme)
