"""Apex Mobility & Engineering Ltd. — Integrated Enterprise Intelligence Platform (Single-Page Streamlit App)."""

from __future__ import annotations

import os

os.environ.setdefault("DISABLE_SQLALCHEMY_CEXT", "1")

from datetime import date
import streamlit as st

from ai.ai_service import get_ai_service
from analytics.filter_options import load_filter_options
from app_core.config import get_config
from app_core.db import check_db_health
from app_core.filters import GlobalFilters
from app_core.theme import build_theme_css, get_theme
from views.cross_functional import render_cross_functional
from views.executive import render_executive
from views.finance import render_finance
from views.inventory import render_inventory
from views.manufacturing import render_manufacturing
from views.organisation import render_organisation
from views.procurement import render_procurement
from views.product import render_product
from views.quality import render_quality
from views.sales import render_sales

st.set_page_config(
    page_title="Apex Mobility & Engineering | Enterprise Intelligence",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

NAV_SECTIONS = [
    "Executive Overview",
    "Organisation",
    "Product",
    "Procurement",
    "Inventory",
    "Manufacturing",
    "Quality",
    "Sales",
    "Finance",
    "Cross-Functional Intelligence",
]


@st.cache_data(ttl=3600, show_spinner=False)
def _cached_filter_options():
    return load_filter_options()


def main() -> None:
    cfg = get_config()

    # Sidebar: Theme Switcher + Global Enterprise Filters + System Status
    with st.sidebar:
        st.markdown(f"### {cfg.app_title}")
        st.caption("Institutional Decision Support Terminal")

        theme_choice = st.radio(
            "Display Theme",
            ["Light Institutional", "Premium Dark Terminal"],
            index=0,
            key="theme_selector",
        )
        theme = get_theme(theme_choice)

        health = check_db_health()
        if not health["connected"]:
            st.error(f"Database connection failed: {health['error']}")
            st.stop()

        opts = _cached_filter_options()
        bounds = opts["date_bounds"].iloc[0]
        min_d = bounds["min_date"] if isinstance(bounds["min_date"], date) else date(2022, 1, 1)
        max_d = bounds["max_date"] if isinstance(bounds["max_date"], date) else date(2026, 12, 31)

        def _clear_all_filters() -> None:
            st.session_state["global_date_range"] = (min_d, max_d)
            st.session_state["global_granularity"] = "Year"
            st.session_state["global_comp_mode"] = "Prior Period"
            st.session_state["global_entities"] = []
            st.session_state["global_plants"] = []
            st.session_state["global_categories"] = []
            for pk in ("org_roster_page", "prod_sku_page", "proc_po_page", "inv_bal_page", "mfg_order_page", "qual_nc_page", "sales_cust_page", "fin_ar_page"):
                st.session_state[pk] = 1

        st.markdown("---")
        hdr_f1, hdr_f2 = st.columns([2.1, 1.4])
        with hdr_f1:
            st.markdown("#### Global Filters")
        with hdr_f2:
            st.button(
                "Clear Filters",
                key="btn_clear_filters",
                on_click=_clear_all_filters,
                use_container_width=True,
                help="Reset all global filters to full dataset defaults",
            )

        if "global_date_range" not in st.session_state:
            st.session_state["global_date_range"] = (min_d, max_d)
        if "global_granularity" not in st.session_state:
            st.session_state["global_granularity"] = "Year"
        if "global_comp_mode" not in st.session_state:
            st.session_state["global_comp_mode"] = "Prior Period"
        if "global_entities" not in st.session_state:
            st.session_state["global_entities"] = []
        if "global_plants" not in st.session_state:
            st.session_state["global_plants"] = []
        if "global_categories" not in st.session_state:
            st.session_state["global_categories"] = []

        date_range = st.date_input(
            "Reporting Window",
            min_value=min_d,
            max_value=max_d,
            key="global_date_range",
        )
        if isinstance(date_range, tuple) and len(date_range) == 2:
            start_d, end_d = date_range
        else:
            start_d, end_d = min_d, max_d
        if start_d > end_d:
            start_d, end_d = end_d, start_d

        granularity = st.selectbox("Time Granularity", ["Month", "Quarter", "Year"], key="global_granularity")
        comp_mode = st.selectbox("Period Comparison", ["Prior Period", "Prior Year", "None"], key="global_comp_mode")

        ent_df = opts["entities"]
        ent_map = {f"{r['entity_code']} — {r['entity_name']}": int(r["legal_entity_id"]) for _, r in ent_df.iterrows()}
        sel_ents = st.multiselect("Legal Entities (12)", list(ent_map.keys()), key="global_entities")
        ent_ids = tuple(ent_map[x] for x in sel_ents)

        plt_df = opts["plants"]
        if ent_ids:
            plt_df = plt_df[plt_df["legal_entity_id"].isin(ent_ids)]
        plt_map = {f"{r['plant_code']} — {r['plant_name']} ({r['plant_type']})": int(r["plant_id"]) for _, r in plt_df.iterrows()}
        sel_plts = st.multiselect("Manufacturing Plants (40)", list(plt_map.keys()), key="global_plants")
        plt_ids = tuple(plt_map[x] for x in sel_plts)

        cat_df = opts["categories"]
        cat_map = {str(r["category_name"]): int(r["category_id"]) for _, r in cat_df.iterrows()}
        sel_cats = st.multiselect("Product Categories (80)", list(cat_map.keys()), key="global_categories")
        cat_ids = tuple(cat_map[x] for x in sel_cats)

        st.markdown("---")
        ai_svc = get_ai_service().usage_status()
        ai_badge = f"OpenAI ({ai_svc['model']})" if ai_svc["ai_enabled"] else "Stage-A Deterministic AI"
        st.caption(f"**DB:** `{cfg.pg_database}` ({health['tables']} tables, {health['matviews']} MVs)")
        st.caption(f"**AI Engine:** `{ai_badge}`")
        st.caption(f"**LLM Calls Today:** {ai_svc['calls_today']} / {ai_svc['daily_limit']}")

    # Inject active theme CSS
    st.markdown(build_theme_css(theme), unsafe_allow_html=True)

    filters = GlobalFilters(
        start_date=start_d,
        end_date=end_d,
        legal_entity_ids=ent_ids,
        plant_ids=plt_ids,
        category_ids=cat_ids,
        granularity=granularity,
        comparison_mode=comp_mode,
    )

    # Top Institutional Header Banner
    st.markdown(
        f"""
        <div class="apex-header">
            <div>
                <div class="apex-brand">{cfg.app_title} &mdash; Integrated Enterprise Intelligence</div>
                <div class="apex-sub">{cfg.app_subtitle} &bull; Currency: USD</div>
            </div>
            <div>
                <span class="apex-badge">{filters.to_label()}</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # 10 Horizontal Navigation Sections (Single-Page Experience)
    if "active_section" not in st.session_state:
        st.session_state["active_section"] = NAV_SECTIONS[0]

    nav_weights = [1.0, 1.15, 0.82, 1.15, 0.95, 1.25, 0.82, 0.70, 0.85, 1.38]
    nav_cols = st.columns(nav_weights, gap="small")
    for col, sec in zip(nav_cols, NAV_SECTIONS):
        is_active = st.session_state["active_section"] == sec
        short_lbl = {
            "Executive Overview": "Executive",
            "Cross-Functional Intelligence": "Cross-Functional",
        }.get(sec, sec)
        if col.button(
            short_lbl,
            key=f"nav_{sec}",
            type="primary" if is_active else "secondary",
            use_container_width=True,
        ):
            st.session_state["active_section"] = sec
            st.rerun()

    active = st.session_state["active_section"]
    st.markdown("<div style='height:0.35rem'></div>", unsafe_allow_html=True)

    dispatch = {
        "Executive Overview": render_executive,
        "Organisation": render_organisation,
        "Product": render_product,
        "Procurement": render_procurement,
        "Inventory": render_inventory,
        "Manufacturing": render_manufacturing,
        "Quality": render_quality,
        "Sales": render_sales,
        "Finance": render_finance,
        "Cross-Functional Intelligence": render_cross_functional,
    }
    dispatch[active](filters, theme)


if __name__ == "__main__":
    main()
