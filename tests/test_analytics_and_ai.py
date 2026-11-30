"""Automated verification suite for deterministic SQL/Python analytics, cross-functional workflows, theme engine, and 3-layer AI governance."""

from __future__ import annotations

import os

os.environ.setdefault("DISABLE_SQLALCHEMY_CEXT", "1")

from datetime import date
import plotly.graph_objects as go
import pytest

from ai.ai_anomaly_detector import detect_cross_domain_patterns
from ai.ai_chat_assistant import answer_domain_question
from ai.ai_context_builder import (
    build_cross_functional_context,
    build_domain_context,
    build_executive_advisor_context,
)
from ai.ai_insights_generator import generate_domain_or_enterprise_insight
from ai.ai_response_validator import REQUIRED_INSIGHT_KEYS, validate_insight_payload
from analytics.cross_functional import get_cross_functional_data
from analytics.exec_org_prod import (
    get_executive_data,
    get_organisation_data,
    get_product_data,
)
from analytics.mfg_qual import get_manufacturing_data, get_quality_data
from analytics.proc_inv import get_inventory_data, get_procurement_data
from analytics.sales_fin import get_finance_data, get_sales_data
from app_core.db import check_db_health
from app_core.filters import GlobalFilters
from app_core.theme import build_theme_css, get_theme, style_plotly_figure


@pytest.fixture(scope="module")
def full_filters() -> GlobalFilters:
    return GlobalFilters(
        start_date=date(2022, 1, 1),
        end_date=date(2026, 12, 31),
        granularity="Year",
        comparison_mode="None",
    )


@pytest.fixture(scope="module")
def scoped_filters() -> GlobalFilters:
    return GlobalFilters(
        start_date=date(2025, 1, 1),
        end_date=date(2025, 12, 31),
        legal_entity_ids=(1,),
        granularity="Quarter",
        comparison_mode="Prior Year",
    )


def test_db_health_and_matviews():
    h = check_db_health()
    assert h["connected"] is True
    assert h["tables"] == 112
    assert h["matviews"] == 8


def test_themes_and_plotly_styling():
    light = get_theme("Light Institutional")
    dark = get_theme("Premium Dark Terminal")
    assert light.bg_primary == "#F5F6F8"
    assert light.sidebar_bg == "#172B4D"
    assert light.accent_primary == "#2878C8"
    assert light.accent_gold == "#D5A63C"
    assert dark.bg_primary != light.bg_primary
    assert "--bg-primary: #F5F6F8;" in build_theme_css(light)
    assert "--bg-primary: #0B1220;" in build_theme_css(dark)

    fig = style_plotly_figure(go.Figure(), light, title="Test")
    assert fig.layout.paper_bgcolor == light.bg_card


def test_all_nine_domains_and_reconciliation(full_filters: GlobalFilters):
    exec_d = get_executive_data(full_filters)
    exec_kpis = {k.key: k.value for k in exec_d["kpis"]}
    assert round(exec_kpis["good_qty"]) == 1782000
    assert abs(exec_kpis["invoiced_rev"] - 1261494010.0) < 1.0

    org_d = get_organisation_data(full_filters)
    org_kpis = {k.key: k.value for k in org_d["kpis"]}
    assert int(org_kpis["headcount"]) == 6000
    assert int(org_kpis["plants"]) == 40

    prod_d = get_product_data(full_filters)
    prod_kpis = {k.key: k.value for k in prod_d["kpis"]}
    assert int(prod_kpis["total_skus"]) == 2500

    proc_d = get_procurement_data(full_filters)
    assert proc_d["po_total"] == 30000

    inv_d = get_inventory_data(full_filters)
    inv_kpis = {k.key: k.value for k in inv_d["kpis"]}
    assert round(inv_kpis["on_hand"]) == 39652554

    mfg_d = get_manufacturing_data(full_filters)
    mfg_kpis = {k.key: k.value for k in mfg_d["kpis"]}
    assert round(mfg_kpis["mfg_orders"]) == 36000
    assert round(mfg_kpis["sr_cost"]) == 261000

    qual_d = get_quality_data(full_filters)
    qual_kpis = {k.key: k.value for k in qual_d["kpis"]}
    assert round(qual_kpis["nc_cnt"]) == 28000
    assert round(qual_kpis["complaints"]) == 22000

    sales_d = get_sales_data(full_filters)
    assert round(sales_d["extra"]["unbilled_units"]) == 6478560 - 5074836

    fin_d = get_finance_data(full_filters)
    fin_kpis = {k.key: k.value for k in fin_d["kpis"]}
    assert abs(fin_kpis["gl_rev"] - 1261494010.0) < 1.0
    assert abs(fin_kpis["gl_exp"] - 249997000.0) < 1.0


def test_scoped_filters_and_comparisons(scoped_filters: GlobalFilters):
    exec_d = get_executive_data(scoped_filters)
    rev_kpi = next(k for k in exec_d["kpis"] if k.key == "invoiced_rev")
    assert rev_kpi.prior_value is not None
    assert rev_kpi.delta_pct is not None
    assert len(exec_d["trend"]) == 4  # 4 quarters in 2025


def test_cross_functional_workflows_and_patterns(full_filters: GlobalFilters):
    cf = get_cross_functional_data(full_filters)
    assert len(cf["p2p"]["stages"]) == 5
    assert len(cf["o2c"]["stages"]) == 4
    assert len(cf["q2p"]["breakdown"]) == 4
    assert len(cf["w2p"]) == 40
    assert len(cf["correlations"]) == 6

    patterns = detect_cross_domain_patterns(cf)
    pattern_ids = {p["pattern_id"] for p in patterns}
    assert "O2C-UNBILLED-GAP" in pattern_ids
    assert "MFG-QUAL-PLANT-OUTLIERS" in pattern_ids


def test_three_layer_ai_and_validator(full_filters: GlobalFilters):
    exec_d = get_executive_data(full_filters)
    cf = get_cross_functional_data(full_filters)
    patterns = detect_cross_domain_patterns(cf)
    mfg_d = get_manufacturing_data(full_filters)

    # Layer 1
    l1_ctx = build_domain_context("Manufacturing", "Production Intelligence Analyst", full_filters, mfg_d, mfg_d["anomalies"])
    l1_ins = generate_domain_or_enterprise_insight(l1_ctx, use_llm=False)
    for k in REQUIRED_INSIGHT_KEYS:
        assert k in l1_ins and len(l1_ins[k]) > 10

    # Layer 2
    l2_ctx = build_cross_functional_context(full_filters, cf, patterns)
    l2_ins = generate_domain_or_enterprise_insight(l2_ctx, use_llm=False)
    for k in REQUIRED_INSIGHT_KEYS:
        assert k in l2_ins and len(l2_ins[k]) > 10

    # Layer 3
    l3_ctx = build_executive_advisor_context(full_filters, exec_d, cf, patterns)
    l3_ins = generate_domain_or_enterprise_insight(l3_ctx, use_llm=False)
    for k in REQUIRED_INSIGHT_KEYS:
        assert k in l3_ins and len(l3_ins[k]) > 10

    # Validator governance check (softens prohibited causal/fraud language)
    bad_mock = {k: "This proves fraud and is definitely caused by plant 20." for k in REQUIRED_INSIGHT_KEYS}
    validated = validate_insight_payload(bad_mock, l1_ctx, mode="TestMock")
    assert len(validated["_meta"]["validation_warnings"]) > 0
    assert "definitely caused by" not in validated["performance_summary"].lower()

    # Chat assistant
    ans = answer_domain_question("What plant anomalies exist in Manufacturing?", l1_ctx)
    assert "PL-000020" in ans["answer"]
