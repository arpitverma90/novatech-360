# NOVATECH 360 — Novatech Global Industries Cross-Functional Enterprise Intelligence & Decision Support Platform

An enterprise-grade, AI-powered Business Intelligence and Decision Support Platform built with **Python, PostgreSQL, SQL, Pandas, SQLAlchemy/psycopg2, Plotly.js, and static Web Standards (HTML/CSS/JS)** on top of the **112-table, 12.6M-record Novatech Global Industries manufacturing dataset**—ready to deploy directly on **GitHub Pages** and **Vercel**.

Rather than operating as isolated departmental reports, the platform connects **Procurement → Inventory → Manufacturing → Quality → Sales → Finance & Workforce** into one unified analytical ecosystem powered by a **Calculate First, Interpret Second** two-stage AI architecture.

---

## Live Platform Snapshots

### 1. Executive Overview — Light Institutional Theme (Default)
*Single-page 10-section horizontal navigation, unified global sidebar filters with one-click reset, muted-gold highlights, and real-time enterprise KPIs.*

![Executive Overview - Light Institutional Theme](docs/images/executive_light.png)

### 2. Layer 3 Management Intelligence Advisor (8-Part Standard AI Insights Panel)
*Every workspace includes a standardized 8-section AI brief grounded strictly in validated Stage-A metrics, source table lineage, and active filters—with full deterministic fallback when no OpenAI API key is configured.*

![Management Intelligence Advisor - 8-Part Insights](docs/images/ai_advisor_light.png)

### 3. Manufacturing Operations — Premium Dark Terminal Theme
*Switchable dark terminal theme sharing the exact same financial logic and PostgreSQL aggregations, surfacing routing run-time variances, unplanned downtime, and plant-level rejection outliers.*

![Manufacturing Operations - Premium Dark Terminal](docs/images/manufacturing_dark.png)

### 4. Cross-Functional Enterprise Intelligence (Workflows A–F)
*End-to-end process diagnostics connecting Procure-to-Pay, Plan-to-Produce, Order-to-Cash, Quality-to-Profitability, Inventory-to-Working-Capital, and Workforce-to-Production.*

![Cross-Functional Intelligence - Premium Dark Terminal](docs/images/cross_functional_dark.png)

---

## Architectural Philosophy: Calculate First, Interpret Second

```
┌────────────────────────────────────────────────────────────────────────────┐
│  PostgreSQL (`novatech`: 10 Schemas, 112 Tables, 12,601,444 Rows, 387 FKs) │
│  + 34 Performance Indexes & 8 Pre-Aggregated Materialized Views (`analytics`)│
└──────────────────────────────────┬─────────────────────────────────────────┘
                                   │  Stage A: Deterministic SQL & Python
                                   ▼
┌────────────────────────────────────────────────────────────────────────────┐
│  analytics/  (Pre-aggregated joins, Period YoY/MoM deltas, Z-score/IQR     │
│  anomaly detection, Pearson/Spearman correlations, 6 E2E workflows A–F)    │
└──────────────┬───────────────────────────────────────────┬─────────────────┘
               │                                           │  Compact Stage-A
               ▼                                           ▼  JSON Evidence
┌──────────────────────────────┐             ┌───────────────────────────────┐
│  Static Web BI Terminal      │             │  Stage B: 3-Layer AI Engine   │
│  • index.html / app.js       │             │  • Layer 1: 9 Domain Analysts │
│  • 10 Horizontal Workspaces  │◄────────────┤  • Layer 2: Cross-Functional  │
│  • Light / Dark Themes       │             │  • Layer 3: Executive Advisor │
│  • GitHub Pages & Vercel     │             │  • Validator + JSONL Audit Log│
└──────────────────────────────┘             └───────────────────────────────┘
```

### Core Design Principles
- **No LLM Arithmetic on Raw Data:** All KPIs, financial ratios, period comparisons, statistical anomalies (`|z| >= 2.0` and IQR), and cross-domain correlations are deterministically computed in PostgreSQL and Python before any data reaches the AI layer.
- **Anti-Fan-Out BI Join Discipline:** Child transactional tables (`purchase_order_lines`, `goods_receipt_lines`, `shipment_lines`, `sales_invoice_lines`, `production_outputs`, `material_consumption`, `journal_lines`) are aggregated to their parent keys before joining to sibling tables.
- **Zero-API Resilience:** If `OPENAI_API_KEY` is omitted or unavailable, all dashboards, charts, paginated registers, 8-part AI insight panels, and domain Q&A assistants operate seamlessly via deterministic Stage-A structured synthesis.

---

## 10 Integrated Workspaces

| # | Workspace | Analyst Role (Layer 1 / 2 / 3) | Key Analytical Scope & Primary Schemas |
|---|---|---|---|
| 1 | **Executive Overview** | *Management Intelligence Advisor (L3)* | C-suite KPI pulse, entity scoreboard, cross-functional alerts (`sales`, `procurement`, `manufacturing`, `organization`, `finance`, `inventory`) |
| 2 | **Organisation** | *Workforce Intelligence Analyst (L1)* | 6,000 employees, 40 plants, 6M-row attendance rate (`98.97%`), shift allocation, department overtime, paginated directory (`organization`) |
| 3 | **Product** | *Product Intelligence Analyst (L1)* | 2,500 SKUs (1,500 Make / 1,000 Buy), revisions, 15-position BOMs (6 required / 9 optional), scrap allowances, MRP lead times (`product`) |
| 4 | **Procurement** | *Procurement Intelligence Analyst (L1)* | PO spend (`$1.18B`), 30K POs, supplier risk/scorecards, GR acceptance/rejections, purchase returns, catalogue PPV (`procurement`, `supplier`) |
| 5 | **Inventory** | *Inventory Intelligence Analyst (L1)* | 39.65M-unit closing valuation (`$4.34B`), 1.2M movement ledger, Stores/Dispatch/Quarantine exposure, DIO, cycle count accuracy (`inventory`) |
| 6 | **Manufacturing** | *Production Intelligence Analyst (L1)* | 36K production orders (`1.78M` good units, `99.00%` yield), routing run-time variance (`+33.82%`), downtime, scrap/rework (`manufacturing`) |
| 7 | **Quality** | *Quality Intelligence Analyst (L1)* | 75K final inspections, 390K characteristic measurements, 28K NCs, CAPA cycle time, customer complaints & warranty cost, audits (`quality`) |
| 8 | **Sales** | *Sales Intelligence Analyst (L1)* | 48K sales orders, fill rates, split shipments, `21.67%` unbilled shipment gap (`1.40M` units), segments, dealer targets, returns (`sales`) |
| 9 | **Finance** | *Financial Intelligence Analyst (L1)* | GL P&L/trial balance (`$1.26B` revenue, `$250.0M` expense), approved budgets, AR/AP settlement lag (~23d), bank reconciliation (`finance`) |
| 10 | **Cross-Functional Intelligence** | *Cross-Functional Analyst (L2)* | Integrated workflows **A–F**, Cash Conversion Cycle, Cost of Poor Quality (`$8.16M`), correlation tests, and investigation hypotheses |

---

## Six Cross-Functional Analytical Workflows (A–F)

1. **A. Procure-to-Pay:** `Purchase Orders → Goods Receipts → Quality Acceptance/Rejection → Inventory → Supplier Bills → AP Payments`
2. **B. Plan-to-Produce:** `Products → BOM (Required vs. Optional) → Material Consumption → Production Operations & Downtime → Output & Yield`
3. **C. Order-to-Cash:** `Customers → Sales Orders → Shipments → Sales Invoices (Unbilled Shipment Gap) → AR Subledger → Cash Collection`
4. **D. Quality-to-Profitability:** `Rejected Production + Scrap + Rework + Customer Warranty Resolutions + Sales Return Credits vs. Revenue (COPQ)`
5. **E. Inventory-to-Working-Capital:** `Inventory Holding (DIO) + AR Settlement Days (DSO Proxy) − AP Settlement Days (DPO Proxy) → Cash Conversion Cycle`
6. **F. Workforce-to-Production:** `Attendance & Overtime Hours → Shift Allocation → Plant Production Output & Rejection Rates`

*(Correlation tests explicitly distinguish empirical associations and investigation hypotheses from proven causation.)*

---

## Three-Layer AI Intelligence & Governance

Every tab embeds the **8-Part Standard AI Insights Panel** plus a **Domain-Aware Natural-Language Chat Assistant**:
1. **Performance Summary**
2. **Positive Developments**
3. **Areas of Concern**
4. **Anomaly Detection** (Z-score `|z| >= 2.0`, IQR outliers, cross-domain divergence rules)
5. **Possible Explanations (Hypotheses)**
6. **Business Impact**
7. **Recommended Actions**
8. **Supporting Evidence & Lineage** (exact KPIs, active filters, reporting window, and source tables)

### Reliability & Audit Controls
- **Output Validation (`ai/ai_response_validator.py`):** Enforces all 8 required sections and flags/softens unsupported causal claims or unverified fraud accusations.
- **Audit Logging:** Every generated insight is persisted with timestamp, layer, domain, active filters, and source table lineage to `logs/ai_audit_log.jsonl`.
- **LLM Caching & Rate Limits (`ai/ai_service.py`):** Caches responses by `(domain, context_hash, prompt)` and enforces configurable daily call caps so routine snapshot exports never trigger redundant API calls.

---

## Institutional Financial Terminal Theme System

Structured via reusable design tokens and CSS variables in [`app_core/theme.py`](app_core/theme.py) with live sidebar switching:

| Token | Light Institutional (Default) | Premium Dark Terminal |
|---|---|---|
| Primary Background | `#F5F6F8` (Off-White) | `#0B1220` (Deep Slate) |
| Sidebar | `#172B4D` (Deep Navy) | `#080E1A` (Midnight Navy) |
| KPI Cards | `#FFFFFF` (White) | `#111C33` (Terminal Navy) |
| Primary Accent | `#2878C8` (Professional Blue) | `#3B82F6` (Terminal Blue) |
| Secondary Accent | `#D5A63C` (Muted Gold) | `#E5B84B` (Warm Gold) |
| Primary / Secondary Text | `#172B4D` / `#65758B` | `#E2E8F0` / `#94A3B8` |

---

## Project Structure

```text
├── index.html                             # Static web dashboard entrypoint (GitHub Pages & Vercel ready)
├── styles.css                             # Light Institutional & Premium Dark Terminal CSS (`color-scheme`, `light-dark()`)
├── app.js                                 # 10-workspace UI, Plotly.js charts, Workflows A–F tabs, search/pagination
├── vercel.json                            # Vercel static routing & JSON cache headers
├── .nojekyll                              # Disables Jekyll processing on GitHub Pages
├── data/                                  # Pre-exported Stage-A JSON snapshots (`meta.json`, `snapshot_*.json`)
├── scripts/
│   └── export_dashboard_data.py           # Exports PostgreSQL Stage-A analytics & 8-part AI briefs to `data/`
├── app_core/
│   ├── config.py                          # .env loader, DB & OpenAI config, Windows CEXT safety flag
│   ├── db.py                              # Pooled SQLAlchemy engine + psycopg2 ThreadedConnectionPool fallback
│   ├── filters.py                         # Shared GlobalFilters & parameterized SQL WHERE builders
│   └── theme.py                           # Light Institutional & Premium Dark Terminal CSS/Plotly tokens
├── analytics/
│   ├── filter_options.py                  # Master entity/plant/category filter metadata & MV WHERE builders
│   ├── kpi_utils.py                       # Safe division, deltas, formatting, Z-score/IQR anomaly detection
│   ├── exec_org_prod.py                   # Executive, Organisation & Product deterministic queries
│   ├── proc_inv.py                        # Procurement & Inventory deterministic queries
│   ├── mfg_qual.py                        # Manufacturing & Quality deterministic queries
│   ├── sales_fin.py                       # Sales & Finance deterministic queries
│   └── cross_functional.py                # Workflows A–F + pure NumPy/Pandas Pearson & Spearman correlations
├── ai/
│   ├── ai_service.py                      # Central reusable OpenAI client with TTL cache & daily limits
│   ├── ai_context_builder.py              # Stage-A JSON packet builders for Layers 1, 2, and 3
│   ├── ai_prompt_templates.py             # Domain-aware prompts & strict anti-hallucination rules
│   ├── ai_anomaly_detector.py             # Cross-domain divergence pattern rules
│   ├── ai_insights_generator.py           # LLM + deterministic offline 8-part insight synthesis
│   ├── ai_chat_assistant.py               # Domain-aware natural-language Q&A assistant
│   └── ai_response_validator.py           # Post-generation validator & JSONL audit logger
├── sql/
│   ├── 04_analytics_indexes_and_views.sql # 34 B-tree indexes & 8 monthly materialized views (`analytics.mv_*`)
│   └── verify_dashboard_kpis.sql          # Standalone SQL audit script for all 10 dashboard sections
├── docs/
│   ├── DEPLOYMENT_AND_ARCHITECTURE.md     # Technical architecture, MV refresh, and deployment guide
│   ├── KPI_SQL_VERIFICATION.md            # Section-by-section KPI SQL queries & verified PostgreSQL values
│   ├── source_to_kpi_mapping.md           # Authoritative table/column/formula Source-to-KPI mapping
│   └── images/                            # Live dashboard snapshots
├── tests/
│   └── test_analytics_and_ai.py           # End-to-end reconciliation, workflow, theme, and AI test suite
├── 01_tables.sql                          # 112-table typed PostgreSQL DDL (10 schemas)
├── 03_foreign_keys.sql                    # 387 deferrable foreign keys
├── consolidated_ddl.sql                   # Combined schema DDL for inspection
├── load_all.sql                           # Full psql database loader
├── validate.sql                           # 112 row-count checks + 30 cross-functional reconciliation assertions
├── requirements.txt                       # Python dependencies
└── .env.example                           # Environment variable template
```

---

## Quickstart & Setup

### 1. Database Setup (PostgreSQL 18 / 15+)
1. Extract the raw dataset archive (`csv/` and `sql/*.*.sql` data payloads, excluded from Git due to GitHub's 100 MB per-file limit—`employee_attendance` alone is 652.85 MB) into the project root.
2. Create the `novatech` database and run the full transactional load + validation:
   ```powershell
   psql -U postgres -c "CREATE DATABASE novatech;"
   psql -X -U postgres -d novatech -f load_all.sql
   ```
3. Apply the analytical performance indexes and 8 monthly materialized views:
   ```powershell
   psql -X -v ON_ERROR_STOP=1 -U postgres -d novatech -f sql/04_analytics_indexes_and_views.sql
   ```

### 2. Python Environment & Configuration
```powershell
python -m pip install -r requirements.txt
Copy-Item .env.example .env
# Edit .env with your PostgreSQL credentials and optional OPENAI_API_KEY
```

### 3. Run Verification Tests, Refresh Snapshots & Preview Locally
```powershell
# Run automated reconciliation, cross-functional, theme, and AI governance tests
python -m pytest -v

# Re-export Stage-A JSON snapshots from PostgreSQL into data/
python scripts/export_dashboard_data.py

# Serve the static GitHub Pages / Vercel dashboard locally
python -m http.server 8501
```
Open **http://localhost:8501** in your browser.

### 4. Deploy to GitHub Pages or Vercel
- **GitHub Pages:** In repository **Settings → Pages**, choose **Deploy from a branch** (`main` / `(root)`). `.nojekyll` and `index.html` at the repository root serve the dashboard directly.
- **Vercel:** Import the repository in Vercel with **Framework Preset: Other** (no build command needed; root directory `.`). `vercel.json` is pre-configured.

---

## Dataset Scope & Key Analytical Notes (`Novatech Global Industries`)
- **Scale & Window:** 112 tables, **12,601,444 records**, **387 foreign keys**, covering **2022-01-01 to 2026-12-31** across **12 Legal Entities**, **40 Plants**, **6,000 Employees**, **2,500 SKUs**, and **1,200 Suppliers**.
- **Currency:** Transactions settle in functional USD (`currency_id = 15`, exchange rate `1.0`).
- **Key Verified Operational Findings Surfaced by the Platform:**
  - **Localized Manufacturing Outliers:** Four plants (`PL-000010`, `PL-000020`, `PL-000030`, `PL-000040`) exhibit an exact `5.00%` rejection rate alongside flat plant overtime allocation (`r = 0.003` between overtime and output across all 40 plants).
  - **Unbilled Shipment Gap:** `100%` of ordered units (`6,478,560`) are shipped, while `5,074,836` units (`78.33%`) are billed—leaving a `21.67%` (`1,403,724`-unit) unbilled shipment gap.
  - **Run-Time & BOM Variances:** Operation run times average `+33.82%` above routing standards, and material consumption runs `+5.71%` above mandatory BOM positions due to optional BOM components.
  - **Financial Integrity:** All 30 cross-functional reconciliation rules in [`validate.sql`](validate.sql) pass with zero violations (`$1.26B` GL revenue balanced against double-entry vouchers, AR/AP subledgers reconciled to allocations and open balances).

For complete formula definitions, KPI verification SQL queries, and operational details, see [`docs/KPI_SQL_VERIFICATION.md`](docs/KPI_SQL_VERIFICATION.md), [`docs/source_to_kpi_mapping.md`](docs/source_to_kpi_mapping.md), and [`docs/DEPLOYMENT_AND_ARCHITECTURE.md`](docs/DEPLOYMENT_AND_ARCHITECTURE.md).
