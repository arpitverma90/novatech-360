"""Workspace 1: Executive Overview (Concise C-Suite View + Layer 3 Executive AI Advisor)."""

from __future__ import annotations

import plotly.graph_objects as go
import streamlit as st

from ai.ai_anomaly_detector import detect_cross_domain_patterns
from ai.ai_context_builder import build_executive_advisor_context
from analytics.cross_functional import get_cross_functional_data
from analytics.exec_org_prod import get_executive_data
from app_core.components import (
    render_ai_panel,
    render_anomalies_box,
    render_financial_table,
    render_kpi_row,
)
from app_core.filters import GlobalFilters
from app_core.theme import ThemeTokens, style_plotly_figure


@st.cache_data(ttl=600, show_spinner=False)
def _load_exec_cached(cache_key: tuple, filters: GlobalFilters):
    return get_executive_data(filters), get_cross_functional_data(filters)


def render_executive(filters: GlobalFilters, theme: ThemeTokens) -> None:
    """Render concise management-focused Executive Overview and Layer 3 Executive AI Advisor."""
    exec_data, cf_data = _load_exec_cached(filters.to_cache_key(), filters)
    patterns = detect_cross_domain_patterns(cf_data)

    st.subheader("Executive Overview")
    st.caption(
        "Enterprise-wide performance pulse across Revenue, Procurement, Manufacturing, Workforce, Working Capital, and Quality."
    )

    render_kpi_row(exec_data["kpis"], highlight_keys={"invoiced_rev", "yield_pct", "inv_value"}, cols_per_row=4)

    st.markdown("<div style='height:0.65rem'></div>", unsafe_allow_html=True)

    # Management Highlights Strip (Cross-functional key indicators)
    extra = exec_data["extra"]
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Unbilled Shipments", f"{extra['unbilled_ship_pct']:.2f}%", help="Shipped units not yet invoiced")
    c2.metric("Scrap & Rework Cost", f"${extra['scrap_rework_cost']:,.0f}")
    c3.metric("Cash Conversion Cycle", f"{cf_data['i2wc']['ccc_days']:.1f} days")
    c4.metric("Cost of Poor Quality (COPQ)", f"${cf_data['q2p']['total_copq']:,.0f}", f"{cf_data['q2p']['copq_pct_revenue']:.2f}% of rev")

    col_l, col_r = st.columns([1.45, 1.0])
    with col_l:
        trend = exec_data["trend"]
        fig = go.Figure()
        if not trend.empty:
            fig.add_trace(go.Bar(x=trend["period"], y=trend["revenue"], name="Invoiced Revenue", marker_color=theme.chart_palette[0]))
            fig.add_trace(go.Bar(x=trend["period"], y=trend["proc_spend"], name="Procurement Spend", marker_color=theme.chart_palette[1]))
            fig.add_trace(go.Scatter(x=trend["period"], y=trend["quality_loss"], name="Scrap & Rework ($)", yaxis="y2", line=dict(color=theme.accent_gold, width=2.5)))
        fig.update_layout(
            barmode="group",
            yaxis=dict(title="USD"),
            yaxis2=dict(title="Quality Loss (USD)", overlaying="y", side="right", showgrid=False),
        )
        style_plotly_figure(fig, theme, title="Enterprise Revenue vs. Procurement Spend & Quality Loss", height=370)
        st.plotly_chart(fig, use_container_width=True)

    with col_r:
        st.markdown('<div class="section-title">Priority Cross-Functional Alerts</div>', unsafe_allow_html=True)
        if not patterns:
            st.success("No cross-functional divergence alerts triggered under current filters.")
        else:
            for p in patterns[:4]:
                sev_cls = {"High": "pill-red", "Medium": "pill-amber", "Info": "pill-blue"}.get(p["severity"], "pill-blue")
                st.markdown(
                    f"""
                    <div class="section-card" style="padding:0.65rem 0.85rem;margin-bottom:0.5rem;">
                        <div><span class="pill {sev_cls}">{p['severity']}</span> <strong>{p['title']}</strong></div>
                        <div style="font-size:0.80rem;margin-top:0.3rem;color:var(--text-primary);">{p['observed_fact']}</div>
                        <div style="font-size:0.76rem;margin-top:0.2rem;color:var(--text-secondary);">Domains: {', '.join(p['domains'])}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

    render_financial_table(
        exec_data["entity_summary"][["entity_code", "entity_name", "revenue", "good_qty", "rej_qty", "yield_pct", "quality_loss"]],
        title="Legal Entity Performance Scoreboard",
        currency_cols={"revenue", "quality_loss"},
        pct_cols={"yield_pct"},
        int_cols={"good_qty", "rej_qty"},
    )

    with st.expander("Entity-Level Anomaly Monitor", expanded=False):
        render_anomalies_box(exec_data["anomalies"], title="")

    # Layer 3 Executive AI Advisor
    exec_ctx = build_executive_advisor_context(filters, exec_data, cf_data, patterns)
    render_ai_panel("Executive Overview", exec_ctx, filters, theme)
