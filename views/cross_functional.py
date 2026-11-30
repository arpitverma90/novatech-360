"""Workspace 10: Cross-Functional Intelligence (Workflows A-F, Correlations & Layer 2 Cross-Functional AI Analyst)."""

from __future__ import annotations

import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from ai.ai_anomaly_detector import detect_cross_domain_patterns
from ai.ai_context_builder import build_cross_functional_context
from analytics.cross_functional import get_cross_functional_data
from app_core.components import render_ai_panel, render_financial_table
from app_core.filters import GlobalFilters
from app_core.theme import ThemeTokens, style_plotly_figure


@st.cache_data(ttl=600, show_spinner=False)
def _load_cf_cached(cache_key: tuple, filters: GlobalFilters):
    return get_cross_functional_data(filters)


def render_cross_functional(filters: GlobalFilters, theme: ThemeTokens) -> None:
    cf = _load_cf_cached(filters.to_cache_key(), filters)
    patterns = detect_cross_domain_patterns(cf)

    st.subheader("Cross-Functional Enterprise Intelligence")
    st.caption(
        "End-to-end diagnostic workflows linking Procurement -> Inventory -> Manufacturing -> Quality -> Sales -> Finance & Workforce. "
        "Statistical associations are reported explicitly as empirical patterns and hypotheses—never assumed causation."
    )

    # Top Cross-Workflow Metrics Strip (2 balanced rows of 3 so values never truncate)
    r1c1, r1c2, r1c3 = st.columns(3)
    r1c1.metric("P2P GR Reject Rate", f"{cf['p2p']['gr_reject_pct']:.3f}%")
    r1c2.metric("Run-Time Variance vs Std", f"{cf['p2m']['run_var_pct']:+.2f}%")
    r1c3.metric("BOM Consumption Variance", f"{cf['p2m']['cons_variance_pct']:+.2f}%")

    r2c1, r2c2, r2c3 = st.columns(3)
    r2c1.metric("Unbilled Shipments", f"{cf['o2c']['unbilled_pct']:.2f}%")
    r2c2.metric("Cost of Poor Quality (COPQ)", f"${cf['q2p']['total_copq']:,.0f}", f"{cf['q2p']['copq_pct_revenue']:.2f}% of revenue")
    r2c3.metric("Cash Conversion Cycle", f"{cf['i2wc']['ccc_days']:.1f} days", f"DIO {cf['i2wc']['dio_days']:.1f}d")

    # 6 Workflow Tabs inside Cross-Functional Workspace
    wf_tabs = st.tabs(
        [
            "A. Procure-to-Pay",
            "B. Plan-to-Produce",
            "C. Order-to-Cash",
            "D. Quality-to-Profitability",
            "E. Inventory-to-Working-Capital",
            "F. Workforce-to-Production",
        ]
    )

    with wf_tabs[0]:
        c1, c2 = st.columns([1.2, 1.0])
        with c1:
            p2p_df = cf["p2p"]["stages"]
            fig = px.bar(p2p_df, x="stage", y="value_usd", color_discrete_sequence=[theme.chart_palette[0]])
            fig.update_layout(xaxis=dict(title=""), yaxis=dict(title="USD Value"))
            style_plotly_figure(fig, theme, title="Workflow A: Procure-to-Pay Value Funnel", height=320)
            st.plotly_chart(fig, use_container_width=True)
        with c2:
            render_financial_table(p2p_df, title="Procure-to-Pay Stage Reconciliation", currency_cols={"value_usd"}, int_cols={"units"})

    with wf_tabs[1]:
        p2m = cf["p2m"]
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Planned -> Released", f"{p2m['released_qty']:,.0f}", f"of {p2m['planned_qty']:,.0f}")
        m2.metric("Good vs Rejected", f"{p2m['good_qty']:,.0f}", f"{p2m['rejected_qty']:,.0f} rejected")
        m3.metric("BOM Expected vs Actual", f"{p2m['actual_consumed_qty']:,.0f}", f"{p2m['cons_variance_pct']:+.2f}% vs req")
        m4.metric("Unplanned Downtime", f"{p2m['unplanned_dt_hours']:,.1f} hrs", f"Run Var: {p2m['run_var_pct']:+.2f}%")

        mc = cf["monthly_cross"]
        fig = go.Figure()
        if not mc.empty:
            fig.add_trace(go.Bar(x=mc["period"], y=mc["proc_spend"], name="Procurement Spend ($)", marker_color=theme.chart_palette[1]))
            fig.add_trace(go.Scatter(x=mc["period"], y=mc["good_qty"], name="Good Output (Units)", yaxis="y2", line=dict(color=theme.accent_gold, width=2.5)))
        fig.update_layout(yaxis=dict(title="Procurement Spend ($)"), yaxis2=dict(title="Good Output Units", overlaying="y", side="right", showgrid=False))
        style_plotly_figure(fig, theme, title="Workflow B: Upstream Procurement Spend vs. Production Output", height=320)
        st.plotly_chart(fig, use_container_width=True)

    with wf_tabs[2]:
        c1, c2 = st.columns([1.2, 1.0])
        with c1:
            o2c_df = cf["o2c"]["stages"]
            fig = px.bar(o2c_df, x="stage", y="value_usd", color_discrete_sequence=[theme.chart_palette[1]])
            fig.update_layout(xaxis=dict(title=""), yaxis=dict(title="USD Value"))
            style_plotly_figure(fig, theme, title="Workflow C: Order-to-Cash Realization Funnel", height=320)
            st.plotly_chart(fig, use_container_width=True)
        with c2:
            render_financial_table(o2c_df, title="Order-to-Cash Stage Reconciliation", currency_cols={"value_usd"}, int_cols={"units"})

    with wf_tabs[3]:
        c1, c2 = st.columns([1.2, 1.0])
        with c1:
            qdf = cf["q2p"]["breakdown"]
            fig = px.bar(qdf, x="cost_component", y="cost_usd", color="cost_component", color_discrete_sequence=list(theme.chart_palette))
            fig.update_layout(showlegend=False, xaxis=dict(title=""), yaxis=dict(title="Cost (USD)"))
            style_plotly_figure(fig, theme, title="Workflow D: Cost of Poor Quality (COPQ) Breakdown", height=320)
            st.plotly_chart(fig, use_container_width=True)
        with c2:
            render_financial_table(qdf, title="Financial Impact of Quality & Returns", currency_cols={"cost_usd"})

    with wf_tabs[4]:
        i2wc = cf["i2wc"]
        wc1, wc2, wc3, wc4 = st.columns(4)
        wc1.metric("DIO (Inventory Holding)", f"{i2wc['dio_days']:.1f} days", f"Stock ${i2wc['inventory_value']:,.0f}")
        wc2.metric("AR Settlement (DSO Proxy)", f"{i2wc['ar_settlement_days']:.1f} days", f"Open AR ratio {i2wc['dso_open_days']:.1f}d")
        wc3.metric("AP Settlement (DPO Proxy)", f"{i2wc['ap_settlement_days']:.1f} days", f"Open AP ratio {i2wc['dpo_open_days']:.1f}d")
        wc4.metric("Cash Conversion Cycle", f"{i2wc['ccc_days']:.1f} days", "DIO + AR Days - AP Days")

        wc_df = [
            {"component": "Days Inventory Outstanding (DIO)", "days": round(i2wc["dio_days"], 1)},
            {"component": "AR Settlement Days", "days": round(i2wc["ar_settlement_days"], 1)},
            {"component": "AP Settlement Days (-)", "days": -round(i2wc["ap_settlement_days"], 1)},
            {"component": "Net Cash Conversion Cycle (CCC)", "days": round(i2wc["ccc_days"], 1)},
        ]
        fig = px.bar(wc_df, x="component", y="days", color="component", color_discrete_sequence=list(theme.chart_palette))
        fig.update_layout(showlegend=False, xaxis=dict(title=""), yaxis=dict(title="Days"))
        style_plotly_figure(fig, theme, title="Workflow E: Cash Conversion Cycle Decomposition", height=310)
        st.plotly_chart(fig, use_container_width=True)

    with wf_tabs[5]:
        w2p = cf["w2p"]
        c1, c2 = st.columns(2)
        with c1:
            fig = px.scatter(
                w2p,
                x="overtime_hours",
                y="good_qty",
                size="present_shifts",
                color="plant_type",
                hover_name="plant_code",
                color_discrete_sequence=list(theme.chart_palette),
            )
            fig.update_layout(xaxis=dict(title="Overtime Hours"), yaxis=dict(title="Good Production Output (Units)"))
            style_plotly_figure(fig, theme, title="Workflow F: Plant Overtime Hours vs. Production Output", height=350)
            st.plotly_chart(fig, use_container_width=True)
        with c2:
            fig2 = px.scatter(
                w2p,
                x="unplanned_dt_hours",
                y="mfg_reject_pct",
                size="orders" if "orders" in w2p.columns else None,
                color="plant_type",
                hover_name="plant_code",
                color_discrete_sequence=list(theme.chart_palette),
            )
            fig2.update_layout(xaxis=dict(title="Unplanned Downtime (Hours)"), yaxis=dict(title="Rejection Rate (%)"))
            style_plotly_figure(fig2, theme, title="Unplanned Downtime vs. Rejection Rate by Plant", height=350)
            st.plotly_chart(fig2, use_container_width=True)

        render_financial_table(
            w2p[["plant_code", "plant_name", "plant_type", "attendance_rate_pct", "overtime_hours", "good_qty", "mfg_reject_pct", "output_per_present_shift", "quality_loss"]],
            title="Cross-Functional Plant Matrix (Workforce + Manufacturing + Quality)",
            currency_cols={"quality_loss"},
            pct_cols={"attendance_rate_pct", "mfg_reject_pct"},
            int_cols={"good_qty"},
            max_rows=40,
        )

    st.markdown("---")
    render_financial_table(
        cf["correlations"],
        title="Cross-Workflow Statistical Correlation Tests (Correlation != Causation)",
        max_rows=10,
    )

    st.markdown('<div class="section-title" style="margin-top:0.9rem;">Evidence-Backed Investigation Hypotheses</div>', unsafe_allow_html=True)
    if not patterns:
        st.info("No cross-domain divergence flags triggered for active filters.")
    else:
        for i in range(0, len(patterns), 2):
            row_pats = patterns[i : i + 2]
            pcols = st.columns(len(row_pats))
            for col, p in zip(pcols, row_pats):
                sev_cls = {"High": "pill-red", "Medium": "pill-amber", "Info": "pill-blue"}.get(p["severity"], "pill-blue")
                col.markdown(
                    f"""
                    <div class="section-card" style="padding:0.75rem 0.9rem;margin-bottom:0.6rem;height:100%;">
                        <div><span class="pill {sev_cls}">{p['severity']}</span> <strong>{p['title']}</strong></div>
                        <div style="font-size:0.80rem;margin-top:0.35rem;"><strong>Fact:</strong> {p['observed_fact']}</div>
                        <div style="font-size:0.78rem;margin-top:0.25rem;color:var(--text-secondary);"><strong>Hypothesis:</strong> {p['hypothesis']}</div>
                        <div style="font-size:0.74rem;margin-top:0.25rem;color:var(--accent-gold);"><strong>Domains:</strong> {', '.join(p['domains'])}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

    cf_ctx = build_cross_functional_context(filters, cf, patterns)
    render_ai_panel("Cross-Functional Intelligence", cf_ctx, filters, theme)
