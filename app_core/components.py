"""Reusable institutional UI components: KPI cards, alternating financial tables, pagination, and AI panels."""

from __future__ import annotations

import html
from typing import Any

import pandas as pd
import streamlit as st

from ai.ai_chat_assistant import answer_domain_question
from ai.ai_insights_generator import generate_domain_or_enterprise_insight
from ai.ai_service import get_ai_service
from analytics.kpi_utils import KPIResult
from app_core.filters import GlobalFilters
from app_core.theme import ThemeTokens


def render_kpi_row(kpis: list[KPIResult], highlight_keys: set[str] | None = None, cols_per_row: int = 4) -> None:
    """Render responsive institutional KPI cards with optional muted-gold highlights."""
    highlight_keys = highlight_keys or set()
    for i in range(0, len(kpis), cols_per_row):
        chunk = kpis[i : i + cols_per_row]
        cols = st.columns(len(chunk))
        for col, k in zip(cols, chunk):
            gold_cls = " gold" if k.key in highlight_keys else ""
            if k.delta_pct is not None:
                arrow = "▲" if k.delta_pct > 0 else ("▼" if k.delta_pct < 0 else "•")
                delta_html = f'<div class="kpi-delta {k.status}">{arrow} {k.delta_pct:+.2f}% vs prior</div>'
            else:
                badge_lbl = {"good": "On Target", "warn": "Watch", "bad": "Alert", "neutral": "Baseline"}.get(k.status, "Baseline")
                delta_html = f'<div class="kpi-delta {k.status}">{badge_lbl}</div>'

            src_txt = ", ".join(k.source_tables[:2]) if k.source_tables else ""
            sub_html = f'<div class="kpi-sub" title="{html.escape(src_txt)}">Source: {html.escape(src_txt)}</div>' if src_txt else ""
            col.markdown(
                f"""
                <div class="kpi-card{gold_cls}">
                    <div class="kpi-label">{html.escape(k.label)}</div>
                    <div class="kpi-value">{html.escape(k.formatted)}</div>
                    {delta_html}
                    {sub_html}
                </div>
                """,
                unsafe_allow_html=True,
            )


def render_financial_table(
    df: pd.DataFrame,
    title: str = "",
    currency_cols: set[str] | None = None,
    pct_cols: set[str] | None = None,
    int_cols: set[str] | None = None,
    max_rows: int = 50,
) -> None:
    """Render an institutional financial table with alternating row backgrounds and right-aligned numerics."""
    if title:
        st.markdown(f'<div class="section-title">{html.escape(title)}</div>', unsafe_allow_html=True)
    if df is None or df.empty:
        st.info("No records match the current global filters.")
        return

    currency_cols = currency_cols or set()
    pct_cols = pct_cols or set()
    int_cols = int_cols or set()
    view_df = df.head(max_rows).copy()

    headers_html = []
    numeric_cols: set[str] = set()
    for c in view_df.columns:
        is_num = pd.api.types.is_numeric_dtype(view_df[c]) or c in currency_cols or c in pct_cols or c in int_cols
        if is_num:
            numeric_cols.add(c)
        cls = ' class="num-col"' if is_num else ""
        label = str(c).replace("_", " ").title()
        headers_html.append(f"<th{cls}>{html.escape(label)}</th>")

    rows_html = []
    for _, row in view_df.iterrows():
        cells = []
        for c in view_df.columns:
            val = row[c]
            cls = ' class="num-col"' if c in numeric_cols else ""
            if pd.isna(val):
                txt = "—"
            elif c in currency_cols:
                txt = f"${float(val):,.2f}"
            elif c in pct_cols:
                txt = f"{float(val):,.2f}%"
            elif c in int_cols:
                txt = f"{int(round(float(val))):,}"
            elif isinstance(val, (int, float)):
                txt = f"{float(val):,.2f}" if abs(float(val) % 1) > 1e-6 else f"{int(round(float(val))):,}"
            else:
                txt = str(val)
            cells.append(f"<td{cls}>{html.escape(txt)}</td>")
        rows_html.append(f"<tr>{''.join(cells)}</tr>")

    table_html = (
        '<div class="fin-table-wrap"><table class="fin-table">'
        f"<thead><tr>{''.join(headers_html)}</tr></thead>"
        f"<tbody>{''.join(rows_html)}</tbody>"
        "</table></div>"
    )
    st.markdown(table_html, unsafe_allow_html=True)


def render_pagination_controls(state_key: str, total_rows: int, page_size: int = 20) -> int:
    """Render clean pagination bar returning 1-indexed current page."""
    total_pages = max(1, (total_rows + page_size - 1) // page_size)
    curr_page = int(st.session_state.get(state_key, 1))
    curr_page = max(1, min(curr_page, total_pages))

    c1, c2, c3, c4 = st.columns([1.2, 1.2, 3.6, 2.0])
    with c1:
        if st.button("◀ Prev", key=f"{state_key}_prev", disabled=(curr_page <= 1), use_container_width=True):
            curr_page -= 1
            st.session_state[state_key] = curr_page
            st.rerun()
    with c2:
        if st.button("Next ▶", key=f"{state_key}_next", disabled=(curr_page >= total_pages), use_container_width=True):
            curr_page += 1
            st.session_state[state_key] = curr_page
            st.rerun()
    with c3:
        st.caption(f"Page **{curr_page:,}** of **{total_pages:,}** ({total_rows:,} total records)")
    with c4:
        jump = st.number_input(
            "Go to page",
            min_value=1,
            max_value=total_pages,
            value=curr_page,
            step=1,
            key=f"{state_key}_jump",
            label_visibility="collapsed",
        )
        if int(jump) != curr_page:
            st.session_state[state_key] = int(jump)
            st.rerun()
    return curr_page


def render_anomalies_box(anomalies: list[dict[str, Any]], title: str = "Statistical Anomaly & Exception Monitor") -> None:
    """Display deterministic Z-score / IQR anomalies in an institutional table."""
    st.markdown(f'<div class="section-title">{html.escape(title)}</div>', unsafe_allow_html=True)
    if not anomalies:
        st.success("No statistical anomalies (|z| >= 2.0 or IQR outlier) detected under current filters.")
        return
    df = pd.DataFrame(anomalies)
    render_financial_table(df, title="", max_rows=10)


def render_ai_panel(
    domain: str,
    context: dict[str, Any],
    filters: GlobalFilters,
    theme: ThemeTokens,
) -> None:
    """Render the mandatory 8-part AI Insights Panel + Domain-Aware Natural-Language Assistant."""
    st.markdown("---")
    analyst_role = context.get("analyst_role", f"{domain} Analyst")
    layer_name = context.get("layer", "Layer 1 - Domain Analyst")
    service = get_ai_service()

    hdr_l, hdr_r = st.columns([3.5, 1.5])
    with hdr_l:
        st.markdown(
            f"### {html.escape(analyst_role)} "
            f'<span class="apex-badge">{html.escape(layer_name)}</span>',
            unsafe_allow_html=True,
        )
    with hdr_r:
        cache_key = f"ai_insight::{domain}::{filters.to_cache_key()}"
        llm_clicked = st.button(
            "Run OpenAI Synthesis" if service.is_available() else "Refresh Stage-A Brief",
            key=f"btn_ai_{domain}",
            use_container_width=True,
            help="Computes Stage-B AI narrative from validated Stage-A metrics. Cached per filter context.",
        )

    # Avoid calling external LLM automatically on ordinary reruns unless explicitly requested or already cached
    if llm_clicked:
        st.session_state[cache_key] = generate_domain_or_enterprise_insight(context, use_llm=True)
    elif cache_key not in st.session_state:
        st.session_state[cache_key] = generate_domain_or_enterprise_insight(context, use_llm=False)

    insight = st.session_state[cache_key]
    meta = insight.get("_meta", {})

    st.caption(
        f"**Engine:** `{meta.get('mode', 'Stage-A Deterministic')}` | "
        f"**Scope:** {meta.get('active_filters', filters.to_label())} | "
        f"**Generated:** `{str(meta.get('timestamp_utc', ''))[:19]}Z`"
    )
    if meta.get("validation_warnings"):
        st.warning("AI Output Validator Notes: " + "; ".join(meta["validation_warnings"]))

    sections = [
        ("1. Performance Summary", "performance_summary", ""),
        ("2. Positive Developments", "positive_developments", "green"),
        ("3. Areas of Concern", "areas_of_concern", "amber"),
        ("4. Anomaly Detection", "anomaly_detection", "red"),
        ("5. Possible Explanations (Hypotheses)", "possible_explanations", ""),
        ("6. Business Impact", "business_impact", "gold"),
        ("7. Recommended Actions", "recommended_actions", "green"),
        ("8. Supporting Evidence & Lineage", "supporting_evidence", "gold"),
    ]

    boxes_html = []
    for title_txt, field_key, color_cls in sections:
        body_txt = html.escape(str(insight.get(field_key, "")))
        boxes_html.append(
            f'<div class="ai-box">'
            f'<div class="ai-box-title {color_cls}">{html.escape(title_txt)}</div>'
            f'<div class="ai-box-body">{body_txt}</div>'
            f"</div>"
        )

    st.markdown(f'<div class="ai-panel"><div class="ai-grid">{"".join(boxes_html)}</div></div>', unsafe_allow_html=True)

    # Domain-Aware Natural-Language Assistant
    with st.expander(f"Ask {analyst_role} (Domain-Aware Natural-Language Q&A)", expanded=False):
        q_col, b_col = st.columns([4.5, 1.0])
        with q_col:
            question = st.text_input(
                "Ask a question grounded in active database filters",
                placeholder=f"e.g., What are the top risks or anomalies in {domain} during this period?",
                key=f"chat_input_{domain}",
                label_visibility="collapsed",
            )
        with b_col:
            ask_clicked = st.button("Ask Analyst", key=f"chat_btn_{domain}", use_container_width=True)

        chat_hist_key = f"chat_history::{domain}"
        if chat_hist_key not in st.session_state:
            st.session_state[chat_hist_key] = []

        if ask_clicked and question.strip():
            ans = answer_domain_question(question, context)
            st.session_state[chat_hist_key].insert(0, {"q": question.strip(), "a": ans["answer"], "mode": ans["mode"]})
            st.session_state[chat_hist_key] = st.session_state[chat_hist_key][:5]

        for item in st.session_state[chat_hist_key]:
            st.markdown(f"**Q:** {item['q']}  \n*Mode: `{item['mode']}`*")
            st.markdown(item["a"])
            st.markdown("---")
