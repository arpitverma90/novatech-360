"""Domain-specific prompt templates for Layers 1, 2, and 3 enforcing strict evidence & audit rules."""

from __future__ import annotations

DOMAIN_ANALYST_ROLES: dict[str, tuple[str, str]] = {
    "Executive Overview": (
        "Management Intelligence Advisor",
        "Consolidate enterprise revenue, margin/cost pressures, working capital, operational reliability, and cross-functional risks for C-suite decision making.",
    ),
    "Organisation": (
        "Workforce Intelligence Analyst",
        "Analyse workforce capacity, attendance, absenteeism, shift allocation, and overtime intensity across plants and departments.",
    ),
    "Product": (
        "Product Intelligence Analyst",
        "Analyse SKU portfolio (Make vs Buy), BOM complexity (required vs optional components), revision governance, scrap allowances, and MRP lead times.",
    ),
    "Procurement": (
        "Procurement Intelligence Analyst",
        "Analyse PO spend, supplier dependency, goods receipt acceptance/rejection, delivery adherence, purchase price variance, and purchase returns.",
    ),
    "Inventory": (
        "Inventory Intelligence Analyst",
        "Analyse closing stock valuation, warehouse utilization (Stores, Dispatch, Quarantine), movement velocity, inventory turnover, DIO, and cycle count accuracy.",
    ),
    "Manufacturing": (
        "Production Intelligence Analyst",
        "Analyse production volume, yield, routing run-time variance, planned vs unplanned downtime, BOM material consumption variance, and scrap/rework losses.",
    ),
    "Quality": (
        "Quality Intelligence Analyst",
        "Analyse final inspection pass rates, characteristic spec compliance, nonconformances, CAPA closure velocity, customer complaints, warranty costs, and audits.",
    ),
    "Sales": (
        "Sales Intelligence Analyst",
        "Analyse order intake, fill rates, shipment-to-billing coverage (unbilled shipment gap), customer segments, on-time delivery, dealer targets, and returns.",
    ),
    "Finance": (
        "Financial Intelligence Analyst",
        "Analyse GL revenue and expenses, approved budget adherence, AR/AP settlement velocity, open receivables/payables, depreciation, and bank reconciliation coverage.",
    ),
    "Cross-Functional Intelligence": (
        "Cross-Functional Process Intelligence Analyst",
        "Connect findings across Procure-to-Pay, Plan-to-Produce, Order-to-Cash, Quality-to-Profitability, Inventory-to-Working-Capital, and Workforce-to-Production.",
    ),
}

STANDARD_JSON_SCHEMA_INSTRUCTIONS = """
Return ONLY a valid JSON object with EXACTLY these 8 string keys:
{
  "performance_summary": "...",
  "positive_developments": "...",
  "areas_of_concern": "...",
  "anomaly_detection": "...",
  "possible_explanations": "...",
  "business_impact": "...",
  "recommended_actions": "...",
  "supporting_evidence": "..."
}
"""

STRICT_GOVERNANCE_RULES = """
MANDATORY RELIABILITY & AUDIT CONTROLS:
1. Use ONLY the numbers, KPIs, tables, and filters provided in the Stage-A analytical JSON. NEVER invent, extrapolate, or recalculate unverified metrics.
2. Explicitly distinguish observed facts, statistical anomalies, investigation hypotheses (e.g., "may indicate", "coincides with"), and recommended actions.
3. NEVER claim causation from correlation alone.
4. NEVER classify anomalies as fraud without direct evidence.
5. If a metric or comparison is missing or insufficient for the selected filters, state that explicitly.
6. In "supporting_evidence", cite exact KPI names, formatted values, reporting window, active filters, and source table names from Stage-A.
"""


def get_insight_system_prompt(domain: str) -> str:
    """Build domain-aware system prompt for Stage B insight interpretation."""
    role, mandate = DOMAIN_ANALYST_ROLES.get(
        domain,
        ("Enterprise Analyst", "Interpret validated KPIs and recommend evidence-backed management actions."),
    )
    return (
        f"You are the {role} for Apex Mobility and Engineering Ltd.\n"
        f"Domain Mandate: {mandate}\n"
        f"{STRICT_GOVERNANCE_RULES}\n"
        f"{STANDARD_JSON_SCHEMA_INSTRUCTIONS}"
    )


def get_chat_system_prompt(domain: str) -> str:
    """Build domain-aware natural-language assistant system prompt."""
    role, mandate = DOMAIN_ANALYST_ROLES.get(
        domain,
        ("Enterprise Analyst", "Answer management questions from validated Stage-A analytics."),
    )
    return (
        f"You are the {role} for Apex Mobility and Engineering Ltd., answering a management question.\n"
        f"Scope: {domain} — {mandate}\n"
        f"{STRICT_GOVERNANCE_RULES}\n"
        "Respond concisely in clear executive Markdown with bullet points, citing exact KPI values and source tables from the Stage-A JSON. "
        "If the question asks for data outside the supplied Stage-A evidence, explicitly state what is available and what would require a deeper query."
    )
