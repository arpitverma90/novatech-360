"""Cross-domain pattern & statistical anomaly detector (Stage A deterministic intelligence)."""

from __future__ import annotations

from typing import Any
import pandas as pd

from analytics.kpi_utils import safe_div


def detect_cross_domain_patterns(cf_data: dict[str, Any]) -> list[dict[str, Any]]:
    """Evaluate evidence-backed cross-functional patterns & investigation hypotheses (never assuming causation)."""
    patterns: list[dict[str, Any]] = []

    # 1. Unbilled Shipment Gap (Sales -> Finance AR / Cash Flow)
    unbilled_pct = float(cf_data["o2c"]["unbilled_pct"])
    unbilled_units = float(cf_data["o2c"]["unbilled_units"])
    if unbilled_pct > 5.0:
        patterns.append(
            {
                "pattern_id": "O2C-UNBILLED-GAP",
                "title": "Substantial Unbilled Shipment Gap",
                "domains": ["Sales", "Inventory", "Finance"],
                "severity": "High" if unbilled_pct > 15.0 else "Medium",
                "observed_fact": f"{unbilled_units:,.0f} shipped units ({unbilled_pct:.2f}% of shipped volume) have not been invoiced in sales.sales_invoice_lines.",
                "hypothesis": "Partial shipment billing rules or billing cut-off lags may be delaying revenue recognition and cash collection.",
            }
        )

    # 2. Plant Rejection Rate Outliers (Manufacturing -> Quality -> Finance)
    w2p: pd.DataFrame = cf_data.get("w2p", pd.DataFrame())
    if not w2p.empty and len(w2p) >= 5:
        mean_rej = float(w2p["mfg_reject_pct"].mean())
        std_rej = float(w2p["mfg_reject_pct"].std(ddof=1))
        outliers = w2p[w2p["mfg_reject_pct"] > mean_rej + 1.5 * max(std_rej, 0.1)]
        if not outliers.empty:
            codes = ", ".join(outliers["plant_code"].head(6).tolist())
            max_r = float(outliers["mfg_reject_pct"].max())
            patterns.append(
                {
                    "pattern_id": "MFG-QUAL-PLANT-OUTLIERS",
                    "title": "Localized Plant Rejection Outliers",
                    "domains": ["Manufacturing", "Quality", "Finance"],
                    "severity": "High",
                    "observed_fact": f"Plants [{codes}] exhibit rejection rates up to {max_r:.2f}% vs network mean of {mean_rej:.2f}%.",
                    "hypothesis": "Smaller-batch plants or specific tooling/machine calibration profiles may be driving disproportionately higher per-unit scrap/rework.",
                }
            )

    # 3. Run-Time Variance vs Routing Standard (Manufacturing -> Workforce)
    run_var = float(cf_data["p2m"]["run_var_pct"])
    if abs(run_var) > 15.0:
        patterns.append(
            {
                "pattern_id": "MFG-RUNTIME-VARIANCE",
                "title": "Elevated Manufacturing Run-Time Variance vs Routing Standard",
                "domains": ["Product", "Manufacturing", "Organisation"],
                "severity": "High" if run_var > 25.0 else "Medium",
                "observed_fact": f"Actual operation run time deviates by {run_var:+.2f}% from routing standard minutes, alongside {cf_data['p2m']['unplanned_dt_hours']:,.1f} unplanned downtime hours.",
                "hypothesis": "Tooling downtime, batch sizing, or outdated routing run-time standards may be inflating machine-hour and overtime requirements.",
            }
        )

    # 4. BOM Consumption Above Required Base (Product -> Inventory -> Manufacturing)
    cons_var = float(cf_data["p2m"]["cons_variance_pct"])
    if abs(cons_var) > 3.0:
        patterns.append(
            {
                "pattern_id": "BOM-CONS-DIVERGENCE",
                "title": "Material Consumption Above Required BOM Baseline",
                "domains": ["Product", "Inventory", "Manufacturing"],
                "severity": "Medium",
                "observed_fact": f"Actual material consumption ({cf_data['p2m']['actual_consumed_qty']:,.0f} units) is {cons_var:+.2f}% relative to mandatory BOM positions.",
                "hypothesis": "Selection of optional BOM positions (up to 9 optional components per BOM) or elevated process scrap may explain the additional material draw.",
            }
        )

    # 5. Working Capital & Cash Conversion Cycle (Inventory -> Sales -> Finance)
    ccc = float(cf_data["i2wc"]["ccc_days"])
    dio = float(cf_data["i2wc"]["dio_days"])
    if dio > 90.0 or ccc > 90.0:
        patterns.append(
            {
                "pattern_id": "I2WC-HIGH-DIO",
                "title": "Extended Inventory Holding Driving Cash Conversion Cycle",
                "domains": ["Inventory", "Procurement", "Finance"],
                "severity": "Medium",
                "observed_fact": f"Cash Conversion Cycle is {ccc:.1f} days (DIO {dio:.1f}d + AR settlement {cf_data['i2wc']['ar_settlement_days']:.1f}d - AP settlement {cf_data['i2wc']['ap_settlement_days']:.1f}d).",
                "hypothesis": "High safety/closing stock buffers across 40 plants tie up working capital far longer than the ~23-day AR/AP settlement cycles.",
            }
        )

    # 6. Overtime vs Output Correlation Check (Workforce -> Manufacturing)
    corr_df: pd.DataFrame = cf_data.get("correlations", pd.DataFrame())
    if not corr_df.empty:
        ot_row = corr_df[corr_df["relationship"].str.contains("Overtime", na=False)]
        if not ot_row.empty:
            r_val = ot_row.iloc[0]["pearson_r"]
            p_val = ot_row.iloc[0]["p_value"]
            if r_val is not None:
                patterns.append(
                    {
                        "pattern_id": "WF-OT-PROD-LINK",
                        "title": "Workforce Overtime vs Production Output Relationship",
                        "domains": ["Organisation", "Manufacturing"],
                        "severity": "Info" if abs(float(r_val)) > 0.4 else "Medium",
                        "observed_fact": f"Cross-plant correlation between overtime hours and good output is Pearson r = {r_val} (p = {p_val}, n = {ot_row.iloc[0]['n']}).",
                        "hypothesis": "Positive correlation indicates overtime scales with plant output volume; weak correlation would warrant investigating overtime efficiency.",
                    }
                )

    return patterns
