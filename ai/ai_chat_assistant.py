"""Domain-aware & Executive natural-language AI chat assistant grounded in Stage A analytics."""

from __future__ import annotations

from typing import Any

from ai.ai_prompt_templates import get_chat_system_prompt
from ai.ai_service import get_ai_service


def answer_domain_question(
    question: str,
    context: dict[str, Any],
) -> dict[str, Any]:
    """Answer user natural-language question using validated Stage A context (LLM or grounded offline synthesis)."""
    q = (question or "").strip()
    if not q:
        return {"answer": "Please enter a business question about the active workspace.", "mode": "Info"}

    domain = context.get("domain", "Executive Overview")
    service = get_ai_service()

    if service.is_available():
        sys_prompt = get_chat_system_prompt(domain)
        resp = service.invoke_text(domain, sys_prompt, q, context)
        if resp.get("_status") == "llm_ok" and resp.get("answer"):
            return {
                "answer": resp["answer"],
                "mode": f"OpenAI ({resp.get('_model', 'configured')})" + (" [Cached]" if resp.get("_cached") else ""),
            }

    # Grounded deterministic fallback Q&A (matches question keywords to validated Stage A metrics)
    kpis = context.get("kpis", context.get("enterprise_kpis", []))
    anomalies = context.get("detected_anomalies", [])
    patterns = context.get("cross_domain_patterns", [])
    q_lower = q.lower()

    matched_kpis = [
        k for k in kpis
        if any(tok in k["label"].lower() or tok in k["key"].lower() for tok in q_lower.split() if len(tok) > 2)
    ]
    if not matched_kpis:
        matched_kpis = kpis[:6]

    lines = [
        f"**{context.get('analyst_role', domain)} — Grounded Response**",
        f"*Scope:* `{domain}` | *{context.get('active_filters', '')}*",
        "",
        "**Relevant Validated Metrics:**",
    ]
    for k in matched_kpis:
        delta = f" ({k['delta_pct']:+.2f}% vs prior)" if k.get("delta_pct") is not None else ""
        src = ", ".join(k.get("source_tables", [])[:2])
        lines.append(f"- **{k['label']}**: `{k['formatted']}`{delta} *(Source: `{src}`)*")

    if anomalies and any(w in q_lower for w in ("anomal", "outlier", "risk", "why", "issue", "concern", "plant", "worst", "high")):
        lines.append("")
        lines.append("**Flagged Statistical Anomalies:**")
        for a in anomalies[:4]:
            lines.append(
                f"- `{a['entity']}` on **{a['metric']}**: `{a['value']}` vs mean `{a['baseline_mean']}` (z = {a['z_score']}, {a['severity']})"
            )

    if patterns and any(w in q_lower for w in ("cross", "impact", "affect", "why", "connect", "workflow", "action", "recommend")):
        lines.append("")
        lines.append("**Cross-Functional Patterns (Hypotheses Requiring Verification):**")
        for p in patterns[:3]:
            lines.append(f"- **{p['title']}** ({', '.join(p['domains'])}): {p['observed_fact']} *Hypothesis:* {p['hypothesis']}")

    lines.append("")
    lines.append(
        "*Note: Configure `OPENAI_API_KEY` in `.env` for free-form conversational synthesis; all numbers above are live PostgreSQL Stage-A results.*"
    )
    return {"answer": "\n".join(lines), "mode": "Deterministic Stage-A Q&A"}
