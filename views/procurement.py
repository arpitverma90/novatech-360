"""Workspace 4: Procurement (POs, Supplier Scorecards, GR Rejections, Returns, PPV & Procurement Analyst)."""

from __future__ import annotations

import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from ai.ai_context_builder import build_domain_context
from analytics.proc_inv import get_procurement_data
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
def _load_proc_cached(cache_key: tuple, filters: GlobalFilters, page: int):
    return get_procurement_data(filters, po_page=page, page_size=20)


def render_procurement(filters: GlobalFilters, theme: ThemeTokens) -> None:
    page = int(st.session_state.get("proc_po_page", 1))
    data = _load_proc_cached(filters.to_cache_key(), filters, page)

    st.subheader("Procurement & Supplier Intelligence")
    st.caption("Purchasing efficiency, supplier dependency, goods receipt quality, purchase returns, PPV, and supplier risk.")

    render_kpi_row(data["kpis"], highlight_keys={"po_spend", "gr_reject"}, cols_per_row=4)

    ppv = data["ppv"]
    ps = data["perf_scores"]
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Catalogue Quote PPV", f"${ppv['quote_ppv']:,.2f}", f"{ppv['exceptions']} line variances")
    m2.metric("Supplier Quality Score", f"{float(ps.get('avg_quality') or 0):.2f}/100")
    m3.metric("Supplier Delivery Score", f"{float(ps.get('avg_delivery') or 0):.2f}/100")
    m4.metric("Supplier Cost Score", f"{float(ps.get('avg_cost') or 0):.2f}/100")

    c1, c2 = st.columns([1.35, 1.0])
    with c1:
        tr = data["trend"]
        fig = go.Figure()
        if not tr.empty:
            fig.add_trace(go.Bar(x=tr["period"], y=tr["spend"], name="PO Net Spend ($)", marker_color=theme.chart_palette[0]))
            fig.add_trace(go.Bar(x=tr["period"], y=tr["invoiced_amount"], name="Invoiced ($)", marker_color=theme.chart_palette[2]))
            fig.add_trace(go.Scatter(x=tr["period"], y=tr["gr_reject_pct"], name="GR Reject %", yaxis="y2", line=dict(color=theme.accent_gold, width=2.4)))
        fig.update_layout(barmode="group", yaxis=dict(title="USD"), yaxis2=dict(title="GR Reject %", overlaying="y", side="right", showgrid=False))
        style_plotly_figure(fig, theme, title="Procurement Spend vs. Invoicing & GR Rejection Rate", height=360)
        st.plotly_chart(fig, use_container_width=True)

    with c2:
        risk = data["risk_mix"]
        fig2 = px.bar(risk, x="risk_rating", y="suppliers", color="risk_rating",
                      color_discrete_map={"Low": theme.status_green, "Medium": theme.status_amber, "High": theme.status_red})
        fig2.update_layout(showlegend=False, xaxis=dict(title="Risk Rating"), yaxis=dict(title="Suppliers"))
        style_plotly_figure(fig2, theme, title="Approved Supplier Base by Risk Rating", height=360)
        st.plotly_chart(fig2, use_container_width=True)

    c3, c4 = st.columns([1.0, 1.15])
    with c3:
        render_financial_table(
            data["returns_by_reason"],
            title="Purchase Returns by Reason",
            currency_cols={"return_value"},
            int_cols={"returns", "return_qty"},
        )
    with c4:
        ret = data["returns_by_reason"]
        fig3 = px.bar(ret, x="return_reason", y="return_value", color="return_reason",
                      color_discrete_sequence=list(theme.chart_palette))
        fig3.update_layout(showlegend=False, xaxis=dict(title="Return Reason"), yaxis=dict(title="Return Value (USD)"))
        style_plotly_figure(fig3, theme, title="Purchase Return Value by Reason", height=250)
        st.plotly_chart(fig3, use_container_width=True)

    render_financial_table(
        data["top_suppliers"],
        title="Top 20 Suppliers by Spend & GR Quality",
        currency_cols={"spend_usd"},
        pct_cols={"reject_pct"},
        int_cols={"po_count", "received_qty", "rejected_qty"},
    )

    render_anomalies_box(data["anomalies"], title="Supplier GR Rejection Rate Outliers")

    st.markdown('<div class="section-title">Purchase Orders Register (Paginated)</div>', unsafe_allow_html=True)
    new_page = render_pagination_controls("proc_po_page", data["po_total"], page_size=20)
    if new_page == page:
        render_financial_table(data["po_page"], title="", currency_cols={"net_amount"})

    ctx = build_domain_context("Procurement", "Procurement Intelligence Analyst", filters, data, data["anomalies"])
    render_ai_panel("Procurement", ctx, filters, theme)
