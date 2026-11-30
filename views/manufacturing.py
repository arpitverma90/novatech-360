"""Workspace 6: Manufacturing (Production Orders, Routing Run-Time Variance, Downtime, Scrap/Rework & Production Analyst)."""

from __future__ import annotations

import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from ai.ai_context_builder import build_domain_context
from analytics.mfg_qual import get_manufacturing_data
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
def _load_mfg_cached(cache_key: tuple, filters: GlobalFilters, page: int):
    return get_manufacturing_data(filters, order_page=page, page_size=20)


def render_manufacturing(filters: GlobalFilters, theme: ThemeTokens) -> None:
    page = int(st.session_state.get("mfg_order_page", 1))
    data = _load_mfg_cached(filters.to_cache_key(), filters, page)

    st.subheader("Manufacturing Operations & Production Efficiency")
    st.caption("Production output, yield, routing run-time variances, planned vs. unplanned downtime, material consumption, and plant-level outliers.")

    render_kpi_row(data["kpis"], highlight_keys={"yield_pct", "run_var", "sr_cost"}, cols_per_row=4)

    c1, c2 = st.columns([1.35, 1.0])
    with c1:
        tr = data["trend"]
        fig = go.Figure()
        if not tr.empty:
            fig.add_trace(go.Bar(x=tr["period"], y=tr["good_qty"], name="Good Output (Units)", marker_color=theme.chart_palette[0]))
            fig.add_trace(go.Scatter(x=tr["period"], y=tr["yield_pct"], name="Yield %", yaxis="y2", line=dict(color=theme.accent_gold, width=2.5)))
        fig.update_layout(yaxis=dict(title="Good Units"), yaxis2=dict(title="Yield %", overlaying="y", side="right", showgrid=False, range=[95, 100.2]))
        style_plotly_figure(fig, theme, title="Production Output Volume vs. Yield Rate", height=360)
        st.plotly_chart(fig, use_container_width=True)

    with c2:
        dt = data["downtime_breakdown"].copy()
        if not dt.empty:
            dt["planned_label"] = dt["is_planned"].map({True: "Planned", False: "Unplanned"})
            fig2 = px.bar(
                dt,
                x="downtime_category",
                y="downtime_hours",
                color="planned_label",
                color_discrete_map={"Planned": theme.chart_palette[1], "Unplanned": theme.status_red},
            )
            fig2.update_layout(xaxis=dict(title="Category"), yaxis=dict(title="Hours"))
        else:
            fig2 = go.Figure()
        style_plotly_figure(fig2, theme, title="Machine Downtime (Planned vs. Unplanned)", height=360)
        st.plotly_chart(fig2, use_container_width=True)

    c3, c4 = st.columns(2)
    with c3:
        pl_top = data["by_plant"].head(12)
        fig3 = px.bar(pl_top, x="reject_rate_pct", y="plant_code", orientation="h", color="plant_type",
                      color_discrete_sequence=list(theme.chart_palette))
        fig3.update_layout(yaxis=dict(autorange="reversed", title=""), xaxis=dict(title="Rejection Rate (%)"))
        style_plotly_figure(fig3, theme, title="Highest Rejection-Rate Plants", height=350)
        st.plotly_chart(fig3, use_container_width=True)
    with c4:
        pl_sr = data["by_plant"].sort_values("scrap_rework_cost", ascending=False).head(12)
        fig4 = px.bar(pl_sr, x="scrap_rework_cost", y="plant_code", orientation="h", color="plant_type",
                      color_discrete_sequence=list(theme.chart_palette))
        fig4.update_layout(yaxis=dict(autorange="reversed", title=""), xaxis=dict(title="Scrap & Rework Cost (USD)"))
        style_plotly_figure(fig4, theme, title="Highest Scrap & Rework Cost Plants", height=350)
        st.plotly_chart(fig4, use_container_width=True)

    render_financial_table(
        data["by_plant"].head(16),
        title="Plant Manufacturing Performance (Sorted by Rejection Rate)",
        currency_cols={"scrap_rework_cost"},
        pct_cols={"reject_rate_pct", "run_var_pct"},
        int_cols={"orders", "good_qty", "rejected_qty"},
    )

    render_anomalies_box(data["anomalies"], title="Plant Manufacturing Outliers (Rejection & Run-Time Variance)")

    st.markdown('<div class="section-title">Production Orders Register (Paginated, Highest Rejections First)</div>', unsafe_allow_html=True)
    new_page = render_pagination_controls("mfg_order_page", data["order_total"], page_size=20)
    if new_page == page:
        render_financial_table(data["order_page"], title="", int_cols={"released_quantity", "good_qty", "rejected_qty"})

    ctx = build_domain_context("Manufacturing", "Production Intelligence Analyst", filters, data, data["anomalies"])
    render_ai_panel("Manufacturing", ctx, filters, theme)
