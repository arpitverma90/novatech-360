"""Workspace 7: Quality (Inspections, Spec Compliance, NCs, CAPA, Customer Complaints, Audits & Quality Analyst)."""

from __future__ import annotations

import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from ai.ai_context_builder import build_domain_context
from analytics.mfg_qual import get_quality_data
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
def _load_qual_cached(cache_key: tuple, filters: GlobalFilters, page: int):
    return get_quality_data(filters, nc_page=page, page_size=20)


def render_quality(filters: GlobalFilters, theme: ThemeTokens) -> None:
    page = int(st.session_state.get("qual_nc_page", 1))
    data = _load_qual_cached(filters.to_cache_key(), filters, page)

    st.subheader("Quality Assurance, Compliance & Warranty")
    st.caption("Final inspections, characteristic tolerances, nonconformances, CAPA closure velocity, customer complaints, and audits.")

    render_kpi_row(data["kpis"], highlight_keys={"pass_rate", "spec_pct", "warranty_cost"}, cols_per_row=4)

    c1, c2 = st.columns([1.3, 1.0])
    with c1:
        tr = data["trend"]
        fig = go.Figure()
        if not tr.empty:
            fig.add_trace(go.Bar(x=tr["period"], y=tr["inspections"], name="Inspections", marker_color=theme.chart_palette[1]))
            fig.add_trace(go.Bar(x=tr["period"], y=tr["fail_count"], name="Failed Lots", marker_color=theme.status_red))
            fig.add_trace(go.Scatter(x=tr["period"], y=tr["pass_rate_pct"], name="Pass Rate %", yaxis="y2", line=dict(color=theme.accent_gold, width=2.5)))
        fig.update_layout(barmode="overlay", yaxis=dict(title="Inspection Lots"), yaxis2=dict(title="Pass Rate %", overlaying="y", side="right", showgrid=False, range=[60, 100]))
        style_plotly_figure(fig, theme, title="Inspection Volume vs. Pass Rate Trend", height=360)
        st.plotly_chart(fig, use_container_width=True)

    with c2:
        disp = data["dispositions"]
        fig2 = px.bar(disp, x="disposition_type", y="est_cost_usd", color="disposition_type",
                      color_discrete_sequence=list(theme.chart_palette))
        fig2.update_layout(showlegend=False, xaxis=dict(title="Disposition"), yaxis=dict(title="Estimated Cost (USD)"))
        style_plotly_figure(fig2, theme, title="Nonconformance Dispositions & Estimated Cost", height=360)
        st.plotly_chart(fig2, use_container_width=True)

    c3, c4 = st.columns([1.1, 1.0])
    with c3:
        render_financial_table(
            data["complaints_by_category"],
            title="Customer Complaints & Warranty Cost by Category",
            currency_cols={"resolution_cost"},
            int_cols={"complaints"},
        )
    with c4:
        cc_df = data["complaints_by_category"]
        fig3 = px.bar(cc_df, x="complaint_category", y="resolution_cost", color="severity",
                      color_discrete_sequence=list(theme.chart_palette))
        fig3.update_layout(xaxis=dict(title="Complaint Category"), yaxis=dict(title="Warranty Cost (USD)"))
        style_plotly_figure(fig3, theme, title="Warranty Resolution Cost by Category & Severity", height=270)
        st.plotly_chart(fig3, use_container_width=True)

    render_financial_table(
        data["by_plant"].head(15),
        title="Plant Quality Inspection Scorecard",
        pct_cols={"pass_rate_pct", "defect_rate_pct"},
        int_cols={"inspections", "failed_lots"},
    )

    render_anomalies_box(data["anomalies"], title="Plant Sample Defect Rate Outliers")

    st.markdown('<div class="section-title">Nonconformance Register (Paginated)</div>', unsafe_allow_html=True)
    new_page = render_pagination_controls("qual_nc_page", data["nc_total"], page_size=20)
    if new_page == page:
        render_financial_table(data["nc_page"], title="", int_cols={"quantity_affected"})

    ctx = build_domain_context("Quality", "Quality Intelligence Analyst", filters, data, data["anomalies"])
    render_ai_panel("Quality", ctx, filters, theme)
