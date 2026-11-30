"""Workspace 2: Organisation (Workforce, Attendance, Shifts, Overtime & Workforce Intelligence Analyst)."""

from __future__ import annotations

import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from ai.ai_context_builder import build_domain_context
from analytics.exec_org_prod import get_organisation_data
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
def _load_org_cached(cache_key: tuple, filters: GlobalFilters, page: int):
    return get_organisation_data(filters, roster_page=page, page_size=20)


def render_organisation(filters: GlobalFilters, theme: ThemeTokens) -> None:
    page = int(st.session_state.get("org_roster_page", 1))
    data = _load_org_cached(filters.to_cache_key(), filters, page)

    st.subheader("Organisation & Workforce Analytics")
    st.caption("Workforce roster, 6M-record attendance tracking, shift distribution, overtime intensity, and plant capacity.")

    render_kpi_row(data["kpis"], highlight_keys={"att_rate", "ot_hours"}, cols_per_row=4)

    c1, c2 = st.columns([1.3, 1.0])
    with c1:
        tr = data["trend"]
        fig = go.Figure()
        if not tr.empty:
            fig.add_trace(go.Bar(x=tr["period"], y=tr["overtime_hours"], name="Overtime Hours", marker_color=theme.chart_palette[1]))
            fig.add_trace(go.Scatter(x=tr["period"], y=tr["attendance_rate"], name="Attendance %", yaxis="y2", line=dict(color=theme.accent_gold, width=2.5)))
        fig.update_layout(yaxis=dict(title="Overtime Hours"), yaxis2=dict(title="Attendance %", overlaying="y", side="right", showgrid=False, range=[95, 100.5]))
        style_plotly_figure(fig, theme, title="Attendance Rate vs. Overtime Hours Trend", height=350)
        st.plotly_chart(fig, use_container_width=True)

    with c2:
        dept = data["by_department"]
        fig2 = px.bar(dept, x="overtime_hours", y="department_type", orientation="h", color_discrete_sequence=[theme.chart_palette[0]])
        fig2.update_layout(yaxis=dict(autorange="reversed", title=""), xaxis=dict(title="Overtime Hours"))
        style_plotly_figure(fig2, theme, title="Overtime Hours by Department", height=350)
        st.plotly_chart(fig2, use_container_width=True)

    c3, c4 = st.columns([1.15, 1.0])
    with c3:
        render_financial_table(
            data["by_shift"],
            title="Shift Allocation & Attendance Breakdown",
            pct_cols={"attendance_rate"},
            int_cols={"scheduled_shifts", "present_shifts"},
        )
    with c4:
        sh_df = data["by_shift"]
        fig3 = px.bar(
            sh_df,
            x="shift_name",
            y="overtime_hours",
            color="attendance_rate",
            color_continuous_scale="Blues",
        )
        fig3.update_layout(xaxis=dict(title="Shift"), yaxis=dict(title="Overtime Hours"), coloraxis_showscale=False)
        style_plotly_figure(fig3, theme, title="Overtime Hours by Shift", height=295)
        st.plotly_chart(fig3, use_container_width=True)

    render_financial_table(
        data["by_plant"].head(15),
        title="Top 15 Plants by Overtime Load & Attendance Rate",
        pct_cols={"attendance_rate"},
        int_cols={"scheduled_shifts", "absent_shifts"},
    )

    render_anomalies_box(data["anomalies"], title="Plant Workforce Exception Monitor")

    st.markdown('<div class="section-title">Employee Directory (Paginated)</div>', unsafe_allow_html=True)
    new_page = render_pagination_controls("org_roster_page", data["roster_total"], page_size=20)
    if new_page == page:
        render_financial_table(data["roster_page"], title="")

    ctx = build_domain_context("Organisation", "Workforce Intelligence Analyst", filters, data, data["anomalies"])
    render_ai_panel("Organisation", ctx, filters, theme)
