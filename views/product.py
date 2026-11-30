"""Workspace 3: Product (SKUs, Revisions, BOMs, MRP Lead Times & Product Intelligence Analyst)."""

from __future__ import annotations

import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from ai.ai_context_builder import build_domain_context
from analytics.exec_org_prod import get_product_data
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
def _load_prod_cached(cache_key: tuple, filters: GlobalFilters, page: int):
    return get_product_data(filters, sku_page=page, page_size=20)


def render_product(filters: GlobalFilters, theme: ThemeTokens) -> None:
    page = int(st.session_state.get("prod_sku_page", 1))
    data = _load_prod_cached(filters.to_cache_key(), filters, page)

    st.subheader("Product Portfolio & Engineering BOM Analytics")
    st.caption("SKU Make/Buy mix, product revisions, 15-position BOM structures (6 required / 9 optional), scrap allowances, and MRP lead times.")

    render_kpi_row(data["kpis"], highlight_keys={"total_skus", "released_boms"}, cols_per_row=4)

    c1, c2 = st.columns([1.15, 1.15])
    with c1:
        cat = data["by_category"]
        fig = go.Figure()
        if not cat.empty:
            fig.add_trace(go.Bar(x=cat["category_name"], y=cat["make_count"], name="Make (Assemblies)", marker_color=theme.chart_palette[0]))
            fig.add_trace(go.Bar(x=cat["category_name"], y=cat["buy_count"], name="Buy (Components)", marker_color=theme.chart_palette[1]))
        fig.update_layout(barmode="stack", xaxis=dict(tickangle=-35), yaxis=dict(title="SKU Count"))
        style_plotly_figure(fig, theme, title="Top 20 Product Categories (Make vs. Buy)", height=370)
        st.plotly_chart(fig, use_container_width=True)

    with c2:
        top_p = data["top_revenue_products"]
        fig2 = px.bar(top_p, x="revenue_usd", y="product_code", orientation="h", color_discrete_sequence=[theme.chart_palette[1]], hover_data=["product_name", "category_name"])
        fig2.update_layout(yaxis=dict(autorange="reversed", title=""), xaxis=dict(title="Invoiced Revenue (USD)"))
        style_plotly_figure(fig2, theme, title="Top 15 Revenue-Generating Products", height=370)
        st.plotly_chart(fig2, use_container_width=True)

    bom_s = data["bom_stats"]
    b1, b2, b3 = st.columns(3)
    b1.metric("Released Product Revisions", f"{bom_s['released_revisions']:,}")
    b2.metric("Mandatory BOM Component Lines", f"{bom_s['required_lines']:,}")
    b3.metric("Optional BOM Component Lines", f"{bom_s['optional_lines']:,}")

    render_financial_table(
        data["top_revenue_products"],
        title="Top Products Revenue & Volume Breakdown",
        currency_cols={"revenue_usd"},
        int_cols={"units_billed"},
    )
    render_anomalies_box(data["anomalies"], title="Top SKU Revenue Outlier Detection")

    st.markdown('<div class="section-title">Product Catalog Explorer (Paginated)</div>', unsafe_allow_html=True)
    new_page = render_pagination_controls("prod_sku_page", data["sku_total"], page_size=20)
    if new_page == page:
        render_financial_table(data["sku_page"], title="", currency_cols={"avg_unit_cost"})

    ctx = build_domain_context("Product", "Product Intelligence Analyst", filters, data, data["anomalies"])
    render_ai_panel("Product", ctx, filters, theme)
