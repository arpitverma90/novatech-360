# Novatech Global Industries — Technical & Deployment Documentation

## 1. System Architecture
The platform is a static GitHub Pages & Vercel web dashboard (`index.html`, `styles.css`, `app.js`) backed by pre-exported JSON snapshots (`data/*.json`) generated from PostgreSQL (`novatech` — 10 schemas, 112 tables, 12,601,444 records) using a two-stage analytical & AI architecture:

```
PostgreSQL (112 Tables + 387 FKs + analytics.mv_* Materialized Views)
        │
        ▼  (Stage A: Deterministic SQL & Python Analytics)
analytics/  (exec_org_prod, proc_inv, mfg_qual, sales_fin, cross_functional)
        │
        ├──► scripts/export_dashboard_data.py ──► data/*.json
        │                                               │
        ▼  (Stage B: Structured JSON Evidence)          ▼
ai/  (ai_service, ai_context_builder, ...) ──► Static Web UI (GitHub Pages / Vercel)
```

### Directory Layout
- `index.html`, `styles.css`, `app.js`: Zero-build static dashboard (10 workspaces, Workflows A–F tabs, Light/Dark theme switcher, Plotly.js charts, searchable paginated tables).
- `vercel.json` & `.nojekyll`: Zero-config deployment definitions for Vercel and GitHub Pages.
- `scripts/export_dashboard_data.py`: Refreshes `data/meta.json` and `data/snapshot_*.json` from PostgreSQL.
- `app_core/`:
  - `config.py`: `.env` / environment configuration (`PG_*`, `OPENAI_*`, `DISABLE_SQLALCHEMY_CEXT=1`).
  - `db.py`: Pooled SQLAlchemy engine, parameterized SQL helpers, and SQL-level `LIMIT/OFFSET` pagination.
  - `filters.py`: Unified `GlobalFilters` dataclass and parameterized SQL WHERE builders.
  - `theme.py`: Reusable `ThemeTokens` for **Light Institutional Theme (default)** (`#F5F6F8`, `#172B4D`, `#FFFFFF`, `#2878C8`, `#D5A63C`) and **Premium Dark Terminal Theme** (`#0B1220`, `#111C33`, `#3B82F6`, `#E5B84B`), plus standardized Plotly styling.
- `analytics/`: Stage A deterministic SQL + Python KPI calculations, Z-score/IQR anomaly detection, and all 6 cross-functional workflows (A–F) + Pearson/Spearman correlation matrix.
- `ai/`: Central reusable OpenAI client (`ai_service.py`), 3-layer context builders (`ai_context_builder.py`), domain/executive prompt templates (`ai_prompt_templates.py`), cross-domain pattern detector (`ai_anomaly_detector.py`), deterministic offline + OpenAI synthesis (`ai_insights_generator.py`), natural-language Q&A (`ai_chat_assistant.py`), and response validator + JSONL audit logger (`ai_response_validator.py`).
- `sql/04_analytics_indexes_and_views.sql`: 34 B-tree indexes and 8 monthly materialized views (`analytics.mv_*`) compressing 6M attendance rows, 1.2M inventory movements, and 720K journal lines into sub-second query cubes.
- `docs/source_to_kpi_mapping.md`: Authoritative table/column/formula mapping and join grain rules.

---

## 2. Database & Performance Setup
1. **Load base 112-table dataset** (already completed in `novatech`):
   ```powershell
   psql -U postgres -c "CREATE DATABASE novatech;"
   psql -X -U postgres -d novatech -f load_all.sql
   ```
2. **Apply analytics indexes and materialized views**:
   ```powershell
   psql -X -v ON_ERROR_STOP=1 -U postgres -d novatech -f sql/04_analytics_indexes_and_views.sql
   ```
3. **Refreshing materialized views after future data loads**:
   ```sql
   REFRESH MATERIALIZED VIEW analytics.mv_attendance_monthly;
   REFRESH MATERIALIZED VIEW analytics.mv_product_unit_cost;
   REFRESH MATERIALIZED VIEW analytics.mv_inventory_monthly;
   REFRESH MATERIALIZED VIEW analytics.mv_procurement_monthly;
   REFRESH MATERIALIZED VIEW analytics.mv_manufacturing_monthly;
   REFRESH MATERIALIZED VIEW analytics.mv_sales_monthly;
   REFRESH MATERIALIZED VIEW analytics.mv_gl_monthly;
   REFRESH MATERIALIZED VIEW analytics.mv_quality_monthly;
   ```

---

## 3. Environment Configuration & Running the App
1. Copy `.env.example` to `.env` and fill in your PostgreSQL password (if required) and optional `OPENAI_API_KEY`:
   ```powershell
   Copy-Item .env.example .env
   ```
2. Install dependencies:
   ```powershell
   python -m pip install -r requirements.txt
   ```
3. Run the automated verification suite:
   ```powershell
   python -m pytest -v
   ```
4. Export static JSON snapshots and launch a local preview server (or deploy via GitHub Pages / Vercel):
   ```powershell
   python scripts/export_dashboard_data.py
   python -m http.server 8501
   ```

---

## 4. AI Governance & Reliability Guarantees
- **Calculate First, Interpret Second:** All KPIs, ratios, Z-score/IQR anomalies, and correlations are deterministically calculated in PostgreSQL and Python before any data reaches the AI layer.
- **No Raw Table Dumping:** Only compact, aggregated JSON summaries and active filter metadata are sent to the AI layer.
- **Zero-API Resilience:** If `OPENAI_API_KEY` is absent or an API call fails/hits daily rate caps, the platform seamlessly uses deterministic Stage-A structured synthesis so all 10 workspaces, charts, KPIs, 8-part AI panels, and Q&A remain 100% operational.
- **Audit Trail:** Every generated insight is validated and logged with timestamp, domain, reporting window, active filters, and source table lineage to `logs/ai_audit_log.jsonl`.
