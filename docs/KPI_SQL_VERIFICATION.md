# NOVATECH 360 — Dashboard KPI SQL Verification Reference

**Company:** Novatech Global Industries  
**Platform:** NOVATECH 360  
**Database:** PostgreSQL `novatech` (10 Schemas, 112 Tables, 12,601,444 Rows, Window: `2022-01-01` to `2026-12-31`)  
**Runnable Full Script:** [`sql/verify_dashboard_kpis.sql`](../sql/verify_dashboard_kpis.sql)

> Every SQL query below is verified against PostgreSQL `novatech` for the default **"All Years (2022–2026)"** dashboard window (`2022-01-01` to `2026-12-31`). To audit a single year (for example `FY 2025`), replace `DATE '2022-01-01'` and `DATE '2026-12-31'` with `DATE '2025-01-01'` and `DATE '2025-12-31'`.

---

## Table of Contents
1. [Section 1 — Executive Overview](#section-1--executive-overview)
2. [Section 2 — Organisation & Workforce](#section-2--organisation--workforce)
3. [Section 3 — Product Portfolio & Engineering BOM](#section-3--product-portfolio--engineering-bom)
4. [Section 4 — Procurement & Supplier Intelligence](#section-4--procurement--supplier-intelligence)
5. [Section 5 — Inventory & Warehouse Control](#section-5--inventory--warehouse-control)
6. [Section 6 — Manufacturing Operations](#section-6--manufacturing-operations)
7. [Section 7 — Quality Assurance, Compliance & Warranty](#section-7--quality-assurance-compliance--warranty)
8. [Section 8 — Sales, Fulfilment & Commercial](#section-8--sales-fulfilment--commercial)
9. [Section 9 — Finance, Treasury & General Ledger](#section-9--finance-treasury--general-ledger)
10. [Section 10 — Cross-Functional Enterprise Intelligence (Workflows A–F)](#section-10--cross-functional-enterprise-intelligence-workflows-af)

---

## Section 1 — Executive Overview

| Dashboard KPI | Verified Value (`2022–2026`) | Primary Source |
|---|---|---|
| Invoiced Revenue (Ex-Tax) | `$1,261,494,010.00` (`$1.26B`) | `analytics.mv_sales_monthly` / `sales.sales_invoices` |
| Procurement Spend | `$1,183,680,000.00` (`$1.18B`) | `analytics.mv_procurement_monthly` |
| Good Production Output | `1,782,000` (`1.78M`) | `analytics.mv_manufacturing_monthly` |
| Production Yield Rate | `99.00%` | `analytics.mv_manufacturing_monthly` |
| Workforce Attendance | `98.97%` | `analytics.mv_attendance_monthly` |
| Open Receivables (AR) | `$16,557,004.80` (`$16.56M`) | `finance.customer_invoices` |
| Open Payables (AP) | `$14,098,140.00` (`$14.10M`) | `finance.supplier_bills` |
| Closing Inventory Value | `$4,339,169,413.00` (`$4.34B`) | `inventory.inventory_balances`, `analytics.mv_product_unit_cost` |
| Unbilled Shipments (%) | `21.67%` | `analytics.mv_sales_monthly` |
| Scrap & Rework Cost | `$261,000.00` (`$261,000`) | `analytics.mv_manufacturing_monthly` |
| Cash Conversion Cycle | `2,459.4 days` | See Section 10 (Workflow E) |
| Cost of Poor Quality (COPQ) | `$8,161,740.00` (`0.65%` of rev) | See Section 10 (Workflow D) |

### 1.1 Invoiced Revenue (Ex-Tax)
```sql
SELECT ROUND(COALESCE(SUM(invoiced_amount), 0), 2) AS invoiced_revenue_usd
FROM analytics.mv_sales_monthly
WHERE month_start >= DATE '2022-01-01' AND month_start <= DATE '2026-12-31';

-- Direct base-table cross-check:
SELECT ROUND(COALESCE(SUM(subtotal_amount), 0), 2) AS invoiced_revenue_usd
FROM sales.sales_invoices
WHERE invoice_date BETWEEN DATE '2022-01-01' AND DATE '2026-12-31';
```

### 1.2 Procurement Spend
```sql
SELECT ROUND(COALESCE(SUM(ordered_net_spend), 0), 2) AS procurement_spend_usd
FROM analytics.mv_procurement_monthly
WHERE month_start >= DATE '2022-01-01' AND month_start <= DATE '2026-12-31';
```

### 1.3 Good Production Output & Production Yield Rate
```sql
SELECT
    COALESCE(SUM(good_qty), 0) AS good_production_output_units,
    ROUND(SUM(good_qty) * 100.0 / NULLIF(SUM(good_qty + rejected_qty), 0), 2) AS production_yield_pct
FROM analytics.mv_manufacturing_monthly
WHERE month_start >= DATE '2022-01-01' AND month_start <= DATE '2026-12-31';
```

### 1.4 Workforce Attendance
```sql
SELECT ROUND(SUM(present_shifts) * 100.0 / NULLIF(SUM(scheduled_shifts), 0), 2) AS workforce_attendance_pct
FROM analytics.mv_attendance_monthly
WHERE month_start >= DATE '2022-01-01' AND month_start <= DATE '2026-12-31';
```

### 1.5 Open Receivables (AR) & Open Payables (AP)
```sql
SELECT COALESCE(SUM(open_amount), 0) AS open_ar_usd
FROM finance.customer_invoices
WHERE invoice_date BETWEEN DATE '2022-01-01' AND DATE '2026-12-31';

SELECT COALESCE(SUM(open_amount), 0) AS open_ap_usd
FROM finance.supplier_bills
WHERE bill_date BETWEEN DATE '2022-01-01' AND DATE '2026-12-31';
```

### 1.6 Closing Inventory Value
```sql
SELECT ROUND(COALESCE(SUM(ib.on_hand_quantity * COALESCE(c.avg_unit_cost, 0)), 0), 2) AS closing_inventory_value_usd
FROM inventory.inventory_balances ib
LEFT JOIN analytics.mv_product_unit_cost c ON c.product_id = ib.product_id;
```

### 1.7 Unbilled Shipments (%) & Scrap & Rework Cost
```sql
SELECT ROUND((SUM(shipped_qty) - SUM(invoiced_qty)) * 100.0 / NULLIF(SUM(shipped_qty), 0), 2) AS unbilled_shipments_pct
FROM analytics.mv_sales_monthly
WHERE month_start >= DATE '2022-01-01' AND month_start <= DATE '2026-12-31';

SELECT ROUND(COALESCE(SUM(scrap_cost + rework_cost), 0), 2) AS scrap_rework_cost_usd
FROM analytics.mv_manufacturing_monthly
WHERE month_start >= DATE '2022-01-01' AND month_start <= DATE '2026-12-31';
```

---

## Section 2 — Organisation & Workforce

| Dashboard KPI | Verified Value (`2022–2026`) | Primary Source |
|---|---|---|
| Active Workforce | `6,000` | `organization.employees` |
| Operating Plants | `40` | `organization.plants` |
| Attendance Rate | `98.97%` | `analytics.mv_attendance_monthly` |
| Absenteeism Rate | `1.03%` | `analytics.mv_attendance_monthly` |
| Total Overtime Hours | `269,916.0` | `analytics.mv_attendance_monthly` |
| Avg Overtime / Shift | `2.73 min` | `analytics.mv_attendance_monthly` |
| Rated Plant Capacity | `12,200,000` (`12.20M`) | `organization.plants` |

### 2.1 Active Workforce, Operating Plants & Rated Plant Capacity
```sql
SELECT COUNT(*) AS active_workforce
FROM organization.employees
WHERE employment_status = 'Active';

SELECT
    COUNT(*) AS operating_plants,
    COALESCE(SUM(production_capacity_units), 0) AS rated_plant_capacity
FROM organization.plants;
```

### 2.2 Attendance Rate, Absenteeism Rate, Total Overtime Hours & Avg Overtime / Shift
```sql
SELECT
    ROUND(SUM(present_shifts) * 100.0 / NULLIF(SUM(scheduled_shifts), 0), 2) AS attendance_rate_pct,
    ROUND(SUM(absent_shifts)  * 100.0 / NULLIF(SUM(scheduled_shifts), 0), 2) AS absenteeism_rate_pct,
    ROUND(SUM(overtime_minutes) / 60.0, 1)                                   AS total_overtime_hours,
    ROUND(SUM(overtime_minutes) / NULLIF(SUM(present_shifts), 0), 2)         AS avg_overtime_min_per_shift
FROM analytics.mv_attendance_monthly
WHERE month_start >= DATE '2022-01-01' AND month_start <= DATE '2026-12-31';
```

---

## Section 3 — Product Portfolio & Engineering BOM

| Dashboard KPI | Verified Value (`2022–2026`) | Primary Source |
|---|---|---|
| Active SKU Catalog | `2,500` | `product.products` |
| Manufactured Assemblies | `1,500` | `product.products` |
| Purchased Components | `1,000` | `product.products` |
| Released BOMs | `1,500` | `product.bills_of_materials` |
| Avg BOM Scrap Allowance | `0.38%` | `product.bom_components` |
| Avg MRP Lead Time | `10.5 days` | `product.product_plant_settings` |
| Total Safety Stock Target | `524,940` (`524.9K`) | `product.product_plant_settings` |
| Released Product Revisions | `2,500` | `product.product_revisions` |
| Mandatory BOM Component Lines | `9,000` | `product.bom_components` |
| Optional BOM Component Lines | `13,500` | `product.bom_components` |

### 3.1 SKU Catalog & Make/Buy Split
```sql
SELECT
    COUNT(*) AS total_skus,
    SUM(CASE WHEN make_or_buy = 'Make' THEN 1 ELSE 0 END) AS manufactured_assemblies,
    SUM(CASE WHEN make_or_buy = 'Buy'  THEN 1 ELSE 0 END) AS purchased_components
FROM product.products;
```

### 3.2 Released Revisions, Released BOMs, Mandatory/Optional Lines & Scrap Allowance
```sql
SELECT COUNT(*) AS released_revisions
FROM product.product_revisions
WHERE revision_status = 'Released';

SELECT
    COUNT(DISTINCT b.bom_id) AS released_boms,
    SUM(CASE WHEN NOT bc.is_optional THEN 1 ELSE 0 END) AS mandatory_bom_lines,
    SUM(CASE WHEN bc.is_optional THEN 1 ELSE 0 END) AS optional_bom_lines,
    ROUND(AVG(bc.scrap_percentage), 2) AS avg_bom_scrap_pct
FROM product.bills_of_materials b
JOIN product.bom_components bc ON bc.bom_id = b.bom_id
WHERE b.bom_status = 'Released';
```

### 3.3 Avg MRP Lead Time & Total Safety Stock Target
```sql
SELECT
    ROUND(AVG(lead_time_days), 1) AS avg_mrp_lead_time_days,
    COALESCE(SUM(safety_stock_quantity), 0) AS total_safety_stock_target
FROM product.product_plant_settings;
```

---

## Section 4 — Procurement & Supplier Intelligence

| Dashboard KPI | Verified Value (`2022–2026`) | Primary Source |
|---|---|---|
| PO Net Spend | `$1,183,680,000.00` (`$1.18B`) | `analytics.mv_procurement_monthly` |
| Purchase Orders (MV Category Buckets / Distinct POs) | `90,000` MV (`30,000` distinct POs) | `analytics.mv_procurement_monthly` / `procurement.purchase_orders` |
| Receipt Completion | `90.00%` | `analytics.mv_procurement_monthly` |
| On-Time Receipt Rate | `100.00%` | `analytics.mv_procurement_monthly` |
| GR Rejection Rate | `0.09%` | `analytics.mv_procurement_monthly` |
| Top-10 Supplier Share | `1.40%` | `analytics.mv_procurement_monthly` |
| Avg Supplier Score (Quality / Delivery / Cost) | `87.37 / 100` (`87.0` / `84.5` / `89.5`) | `supplier.supplier_performance_reviews` |
| Purchase Returns Value | `$1,171,100.00` (`$1.17M`) | `procurement.purchase_returns`, `purchase_return_lines` |
| Catalogue Quote PPV | `$0.00` (`0` exceptions) | `procurement.purchase_order_lines`, `supplier.supplier_products` |

> **Audit Note on Purchase Orders Count:** `procurement.purchase_orders` contains **`30,000`** distinct POs. Because `analytics.mv_procurement_monthly` groups by `category_id` (avg. 3 categories per PO), `SUM(po_count)` across MV rows equals `90,000`.

### 4.1 PO Net Spend, Distinct POs, Receipt Completion, On-Time & GR Rejection Rate
```sql
SELECT
    ROUND(SUM(ordered_net_spend), 2)                                          AS po_net_spend_usd,
    (SELECT COUNT(*) FROM procurement.purchase_orders
     WHERE order_date BETWEEN DATE '2022-01-01' AND DATE '2026-12-31')        AS distinct_purchase_orders,
    SUM(po_count)                                                             AS mv_po_category_buckets,
    ROUND(SUM(received_qty) * 100.0 / NULLIF(SUM(ordered_qty), 0), 2)         AS receipt_completion_pct,
    ROUND((SUM(po_line_count) - SUM(late_lines)) * 100.0 / NULLIF(SUM(po_line_count), 0), 2) AS on_time_receipt_pct,
    ROUND(SUM(rejected_qty) * 100.0 / NULLIF(SUM(received_qty), 0), 2)        AS gr_rejection_rate_pct
FROM analytics.mv_procurement_monthly
WHERE month_start >= DATE '2022-01-01' AND month_start <= DATE '2026-12-31';
```

### 4.2 Top-10 Supplier Share (%)
```sql
WITH sup AS (
    SELECT supplier_id, SUM(ordered_net_spend) AS spend_usd
    FROM analytics.mv_procurement_monthly
    WHERE month_start >= DATE '2022-01-01' AND month_start <= DATE '2026-12-31'
    GROUP BY supplier_id
)
SELECT ROUND(
    (SELECT SUM(spend_usd) FROM (SELECT spend_usd FROM sup ORDER BY spend_usd DESC LIMIT 10) t) * 100.0
    / NULLIF((SELECT SUM(spend_usd) FROM sup), 0),
    2
) AS top10_supplier_share_pct;
```

### 4.3 Catalogue Quote PPV, Supplier Review Scores & Purchase Returns Value
```sql
SELECT
    ROUND(COALESCE(SUM((pol.unit_price - COALESCE(sp.last_quoted_price, pol.unit_price)) * pol.ordered_quantity), 0), 2) AS catalogue_quote_ppv_usd,
    COUNT(CASE WHEN ABS(pol.unit_price - COALESCE(sp.last_quoted_price, pol.unit_price)) > 0.01 THEN 1 END) AS ppv_exceptions
FROM procurement.purchase_order_lines pol
JOIN procurement.purchase_orders po ON po.purchase_order_id = pol.purchase_order_id
LEFT JOIN supplier.supplier_products sp ON sp.supplier_product_id = pol.supplier_product_id
WHERE po.order_date BETWEEN DATE '2022-01-01' AND DATE '2026-12-31';

SELECT
    ROUND(AVG(overall_score), 2)  AS avg_supplier_score,
    ROUND(AVG(quality_score), 2)  AS avg_quality_score,
    ROUND(AVG(delivery_score), 2) AS avg_delivery_score,
    ROUND(AVG(cost_score), 2)     AS avg_cost_score
FROM supplier.supplier_performance_reviews
WHERE review_period_end BETWEEN DATE '2022-01-01' AND DATE '2026-12-31';

SELECT ROUND(COALESCE(SUM(prl.return_quantity * COALESCE(prl.estimated_unit_value, 0)), 0), 2) AS purchase_returns_value_usd
FROM procurement.purchase_returns prh
JOIN procurement.purchase_return_lines prl ON prl.purchase_return_id = prh.purchase_return_id
WHERE prh.return_date BETWEEN DATE '2022-01-01' AND DATE '2026-12-31';
```

---

## Section 5 — Inventory & Warehouse Control

| Dashboard KPI | Verified Value (`2022–2026`) | Primary Source |
|---|---|---|
| Closing Inventory Value | `$4,339,169,413.00` (`$4.34B`) | `inventory.inventory_balances`, `analytics.mv_product_unit_cost` |
| Closing On-Hand Units | `39,652,554` (`39.65M`) | `inventory.inventory_balances` |
| Quarantine Stock Share | `2.07%` | `inventory.inventory_balances`, `inventory.warehouses` |
| Annualized Inventory Turnover | `0.15x` | `analytics.mv_inventory_monthly`, `inventory.inventory_balances` |
| Days Inventory Outstanding (DIO) | `2,459.3 days` | `analytics.mv_inventory_monthly`, `inventory.inventory_balances` |
| Cycle Count Accuracy | `99.98%` | `inventory.cycle_count_lines`, `cycle_count_headers` |

### 5.1 Closing Inventory Value, On-Hand Units & Quarantine Share
```sql
SELECT
    ROUND(COALESCE(SUM(ib.on_hand_quantity * COALESCE(c.avg_unit_cost, 0)), 0), 2) AS closing_inventory_value_usd,
    COALESCE(SUM(ib.on_hand_quantity), 0) AS closing_on_hand_units,
    ROUND(
        COALESCE(SUM(CASE WHEN w.is_quarantine_warehouse THEN ib.on_hand_quantity ELSE 0 END), 0) * 100.0
        / NULLIF(SUM(ib.on_hand_quantity), 0),
        2
    ) AS quarantine_stock_share_pct
FROM inventory.inventory_balances ib
JOIN inventory.warehouses w ON w.warehouse_id = ib.warehouse_id
LEFT JOIN analytics.mv_product_unit_cost c ON c.product_id = ib.product_id;
```

### 5.2 Annualized Inventory Turnover & DIO
```sql
WITH bal AS (
    SELECT COALESCE(SUM(ib.on_hand_quantity * COALESCE(c.avg_unit_cost, 0)), 0) AS closing_val
    FROM inventory.inventory_balances ib
    LEFT JOIN analytics.mv_product_unit_cost c ON c.product_id = ib.product_id
),
iss AS (
    SELECT COALESCE(SUM(CASE WHEN transaction_type IN ('Component issue','Customer shipment') THEN gross_value ELSE 0 END), 0) AS issue_val
    FROM analytics.mv_inventory_monthly
    WHERE month_start >= DATE '2022-01-01' AND month_start <= DATE '2026-12-31'
)
SELECT
    ROUND((iss.issue_val * (365.25 / ((DATE '2026-12-31' - DATE '2022-01-01') + 1))) / NULLIF(bal.closing_val, 0), 2) AS annualized_inventory_turnover,
    ROUND(365.25 / NULLIF((iss.issue_val * (365.25 / ((DATE '2026-12-31' - DATE '2022-01-01') + 1))) / NULLIF(bal.closing_val, 0), 0), 1) AS dio_days
FROM bal, iss;
```

### 5.3 Cycle Count Accuracy (%)
```sql
SELECT ROUND((1.0 - (SUM(ABS(ccl.variance_quantity)) / NULLIF(SUM(ccl.system_quantity), 0))) * 100.0, 2) AS cycle_count_accuracy_pct
FROM inventory.cycle_count_lines ccl
JOIN inventory.cycle_count_headers cch ON cch.cycle_count_id = ccl.cycle_count_id
WHERE cch.planned_count_date BETWEEN DATE '2022-01-01' AND DATE '2026-12-31';
```

---

## Section 6 — Manufacturing Operations

| Dashboard KPI | Verified Value (`2022–2026`) | Primary Source |
|---|---|---|
| Production Orders | `36,000` (`36.0K`) | `analytics.mv_manufacturing_monthly` / `manufacturing.production_orders` |
| Good Output Units | `1,782,000` (`1.78M`) | `analytics.mv_manufacturing_monthly` |
| Production Yield | `99.00%` | `analytics.mv_manufacturing_monthly` |
| Run-Time Variance vs Std | `+33.82%` | `analytics.mv_manufacturing_monthly` |
| Unplanned Downtime | `2,216.7 hrs` | `analytics.mv_manufacturing_monthly` |
| Material Consumption Cost | `$2,513,687,200.00` (`$2.51B`) | `analytics.mv_manufacturing_monthly` |
| Scrap & Rework Cost | `$261,000.00` (`$261.0K`) | `analytics.mv_manufacturing_monthly` |

### 6.1 All Manufacturing KPIs
```sql
SELECT
    COALESCE(SUM(order_count), 0)                                                           AS production_orders,
    COALESCE(SUM(good_qty), 0)                                                              AS good_output_units,
    ROUND(SUM(good_qty) * 100.0 / NULLIF(SUM(good_qty + rejected_qty), 0), 2)               AS production_yield_pct,
    ROUND((SUM(actual_run_min) - SUM(std_run_min)) * 100.0 / NULLIF(SUM(std_run_min), 0), 2) AS run_time_variance_vs_std_pct,
    ROUND(SUM(unplanned_downtime_min) / 60.0, 1)                                            AS unplanned_downtime_hours,
    ROUND(SUM(consumed_cost), 2)                                                            AS material_consumption_cost_usd,
    ROUND(SUM(scrap_cost + rework_cost), 2)                                                 AS scrap_and_rework_cost_usd
FROM analytics.mv_manufacturing_monthly
WHERE month_start >= DATE '2022-01-01' AND month_start <= DATE '2026-12-31';
```

---

## Section 7 — Quality Assurance, Compliance & Warranty

| Dashboard KPI | Verified Value (`2022–2026`) | Primary Source |
|---|---|---|
| Final Inspection Pass Rate | `80.00%` | `analytics.mv_quality_monthly` |
| Characteristic In-Spec Rate | `92.82%` | `quality.inspection_results` |
| Nonconformances (NCs) | `28,000` (`28.0K`) | `quality.quality_nonconformances` |
| Avg CAPA Closure Time | `11.4 days` | `quality.corrective_actions` |
| Customer Complaints | `22,000` (`22.0K`) | `quality.customer_complaints` |
| Complaint Resolution Cost | `$1,188,000.00` (`$1.19M`) | `quality.complaint_resolutions` |
| Avg Quality Audit Score | `84.5 / 100` | `quality.quality_audits` |

### 7.1 Final Inspection Pass Rate & Characteristic In-Spec Rate
```sql
SELECT ROUND(SUM(pass_count) * 100.0 / NULLIF(SUM(inspection_count), 0), 2) AS final_inspection_pass_rate_pct
FROM analytics.mv_quality_monthly
WHERE month_start >= DATE '2022-01-01' AND month_start <= DATE '2026-12-31';

SELECT ROUND(SUM(CASE WHEN is_within_spec THEN 1 ELSE 0 END) * 100.0 / NULLIF(COUNT(*), 0), 2) AS characteristic_in_spec_pct
FROM quality.inspection_results
WHERE inspected_at BETWEEN DATE '2022-01-01' AND DATE '2026-12-31';
```

### 7.2 Nonconformances, CAPA Closure Time, Complaints, Warranty Cost & Audits
```sql
SELECT COUNT(*) AS nonconformances
FROM quality.quality_nonconformances
WHERE detected_at BETWEEN DATE '2022-01-01' AND DATE '2026-12-31';

SELECT ROUND(AVG(EXTRACT(EPOCH FROM (completed_at - opened_at)) / 86400.0), 1) AS avg_capa_closure_days
FROM quality.corrective_actions
WHERE opened_at BETWEEN DATE '2022-01-01' AND DATE '2026-12-31';

SELECT
    COUNT(DISTINCT cc.customer_complaint_id) AS customer_complaints,
    ROUND(COALESCE(SUM(cr.resolution_cost), 0), 2) AS complaint_resolution_cost_usd
FROM quality.customer_complaints cc
LEFT JOIN quality.complaint_resolutions cr ON cr.customer_complaint_id = cc.customer_complaint_id
WHERE cc.reported_at BETWEEN DATE '2022-01-01' AND DATE '2026-12-31';

SELECT ROUND(AVG(audit_score), 1) AS avg_quality_audit_score
FROM quality.quality_audits
WHERE planned_start_date BETWEEN DATE '2022-01-01' AND DATE '2026-12-31';
```

---

## Section 8 — Sales, Fulfilment & Commercial

| Dashboard KPI | Verified Value (`2022–2026`) | Primary Source |
|---|---|---|
| Order Intake Value | `$1,610,467,200.00` (`$1.61B`) | `analytics.mv_sales_monthly` |
| Invoiced Sales Revenue | `$1,261,494,010.00` (`$1.26B`) | `analytics.mv_sales_monthly` |
| Order Fill Rate | `100.00%` | `analytics.mv_sales_monthly` |
| Shipment Billing Coverage | `78.33%` | `analytics.mv_sales_monthly` |
| Unbilled Shipments Value | `$348,973,190.00` (`$348.97M`) | `analytics.mv_sales_monthly` |
| Unbilled Shipped Volume | `1,403,724 units` | `analytics.mv_sales_monthly` |
| On-Time Delivery Rate | `100.00%` | `sales.shipments` |
| Avg Delivery Timing vs Expected | `-0.92 days` | `sales.shipments` |
| Sales Returns Credit Value | `$6,712,740.00` (`$6.71M`) | `sales.sales_returns`, `sales.sales_return_lines` |

### 8.1 Order Intake, Invoiced Revenue, Fill Rate, Billing Coverage & Unbilled Gap
```sql
SELECT
    ROUND(COALESCE(SUM(ordered_net_amount), 0), 2)                      AS order_intake_usd,
    ROUND(COALESCE(SUM(invoiced_amount), 0), 2)                         AS invoiced_sales_revenue_usd,
    ROUND(SUM(shipped_qty) * 100.0 / NULLIF(SUM(ordered_qty), 0), 2)    AS order_fill_rate_pct,
    ROUND(SUM(invoiced_qty) * 100.0 / NULLIF(SUM(shipped_qty), 0), 2)   AS shipment_billing_coverage_pct,
    ROUND(SUM(shipped_amount) - SUM(invoiced_amount), 2)                AS unbilled_shipments_value_usd,
    (SUM(shipped_qty) - SUM(invoiced_qty))                              AS unbilled_shipped_units
FROM analytics.mv_sales_monthly
WHERE month_start >= DATE '2022-01-01' AND month_start <= DATE '2026-12-31';
```

### 8.2 On-Time Delivery, Delivery Delta & Sales Returns Credit Value
```sql
SELECT
    ROUND(SUM(CASE WHEN actual_delivery_date <= expected_delivery_date THEN 1 ELSE 0 END) * 100.0 / NULLIF(COUNT(*), 0), 2) AS on_time_delivery_pct,
    ROUND(AVG(actual_delivery_date - expected_delivery_date), 2) AS avg_delivery_delta_days
FROM sales.shipments
WHERE shipment_date BETWEEN DATE '2022-01-01' AND DATE '2026-12-31';

SELECT ROUND(COALESCE(SUM(srl.returned_quantity * COALESCE(srl.unit_credit_amount, 0)), 0), 2) AS sales_returns_credit_usd
FROM sales.sales_returns sr
JOIN sales.sales_return_lines srl ON srl.sales_return_id = sr.sales_return_id
WHERE sr.return_date BETWEEN DATE '2022-01-01' AND DATE '2026-12-31';
```

---

## Section 9 — Finance, Treasury & General Ledger

| Dashboard KPI | Verified Value (`2022–2026`) | Primary Source |
|---|---|---|
| GL Recognized Revenue | `$1,261,494,010.00` (`$1.26B`) | `analytics.mv_gl_monthly` |
| GL Operating & Depr. Expense | `$249,997,000.00` (`$250.00M`) | `analytics.mv_gl_monthly` |
| Approved FY Budget | `$208,375,000.00` (`$208.38M`) | `finance.budgets`, `budget_lines`, `fiscal_periods` |
| Open AR Balance | `$16,557,004.80` (`$16.56M`) | `finance.customer_invoices` |
| AR Collection Rate | `98.75%` | `finance.customer_invoices` |
| Open AP Balance | `$14,098,140.00` (`$14.10M`) | `finance.supplier_bills` |
| Avg AR Settlement Days | `23.18 days` | `finance.receipt_allocations`, `customer_invoices` |
| Avg AP Settlement Days | `23.00 days` | `finance.supplier_payment_allocations`, `supplier_bills` |
| Bank Reconciliation Rate | `12.00%` | `finance.bank_transactions` |
| Bank Inflows (Credits) / Outflows (Debits) | `$1,308,011,705.70` / `$1,136,188,660.00` | `finance.bank_transactions` |

### 9.1 GL Recognized Revenue, GL Expense & Approved FY Budget
```sql
SELECT
    ROUND(COALESCE(SUM(CASE WHEN account_type = 'Revenue' THEN credit_amount - debit_amount ELSE 0 END), 0), 2) AS gl_recognized_revenue_usd,
    ROUND(COALESCE(SUM(CASE WHEN account_type = 'Expense' THEN debit_amount - credit_amount ELSE 0 END), 0), 2) AS gl_operating_and_depr_expense_usd
FROM analytics.mv_gl_monthly
WHERE month_start >= DATE '2022-01-01' AND month_start <= DATE '2026-12-31';

SELECT ROUND(COALESCE(SUM(bl.budget_amount), 0), 2) AS approved_fy_budget_usd
FROM finance.budget_lines bl
JOIN finance.budgets b ON b.budget_id = bl.budget_id
JOIN finance.fiscal_periods fp ON fp.fiscal_period_id = bl.fiscal_period_id
WHERE b.budget_status = 'Approved' AND fp.fiscal_year BETWEEN 2022 AND 2026;
```

### 9.2 Open AR/AP Balances, AR Collection Rate & Settlement Lags
```sql
SELECT
    ROUND(COALESCE(SUM(open_amount), 0), 2) AS open_ar_balance_usd,
    ROUND((SUM(invoice_amount) - SUM(open_amount)) * 100.0 / NULLIF(SUM(invoice_amount), 0), 2) AS ar_collection_rate_pct
FROM finance.customer_invoices
WHERE invoice_date BETWEEN DATE '2022-01-01' AND DATE '2026-12-31';

SELECT ROUND(COALESCE(SUM(open_amount), 0), 2) AS open_ap_balance_usd
FROM finance.supplier_bills
WHERE bill_date BETWEEN DATE '2022-01-01' AND DATE '2026-12-31';

SELECT ROUND(AVG(ra.allocation_date - ci.invoice_date), 2) AS avg_ar_settlement_days
FROM finance.receipt_allocations ra
JOIN finance.customer_invoices ci ON ci.ar_invoice_id = ra.ar_invoice_id
WHERE ci.invoice_date BETWEEN DATE '2022-01-01' AND DATE '2026-12-31';

SELECT ROUND(AVG(pa.allocation_date - sb.bill_date), 2) AS avg_ap_settlement_days
FROM finance.supplier_payment_allocations pa
JOIN finance.supplier_bills sb ON sb.ap_bill_id = pa.ap_bill_id
WHERE sb.bill_date BETWEEN DATE '2022-01-01' AND DATE '2026-12-31';
```

### 9.3 Bank Reconciliation Rate & Cash Flows
```sql
SELECT
    ROUND(SUM(CASE WHEN matched_status = 'Matched' THEN 1 ELSE 0 END) * 100.0 / NULLIF(COUNT(*), 0), 2) AS bank_reconciliation_rate_pct,
    ROUND(COALESCE(SUM(credit_amount), 0), 2) AS bank_inflows_usd,
    ROUND(COALESCE(SUM(debit_amount), 0), 2)  AS bank_outflows_usd
FROM finance.bank_transactions
WHERE transaction_date BETWEEN DATE '2022-01-01' AND DATE '2026-12-31';
```

---

## Section 10 — Cross-Functional Enterprise Intelligence (Workflows A–F)

| Workflow / KPI | Verified Value (`2022–2026`) | Primary Source |
|---|---|---|
| **Workflow A:** P2P GR Reject Rate | `0.092%` | `analytics.mv_procurement_monthly` |
| **Workflow B:** Run-Time Variance vs Std | `+33.82%` | `analytics.mv_manufacturing_monthly` |
| **Workflow B:** BOM Consumption Variance | `+5.71%` | `manufacturing.production_orders`, `product.bom_components`, `mv_manufacturing_monthly` |
| **Workflow C:** Unbilled Shipments | `21.67%` | `analytics.mv_sales_monthly` |
| **Workflow D:** Cost of Poor Quality (COPQ) | `$8,161,740.00` (`0.65%` of rev) | `scrap_rework`, `complaint_resolutions`, `sales_return_lines`, `mv_sales_monthly` |
| **Workflow E:** Cash Conversion Cycle (CCC) | `2,459.4 days` (`DIO 2,459.3 + AR 23.18 - AP 23.00`) | `inventory_balances`, `mv_inventory_monthly`, `receipt_allocations`, `supplier_payment_allocations` |

### 10.1 Workflow B — BOM Consumption Variance vs Mandatory BOM
```sql
WITH bom_req AS (
    SELECT COALESCE(SUM(po.released_quantity * bc.quantity_per_output * (1 + bc.scrap_percentage / 100.0)), 0) AS bom_required_qty
    FROM manufacturing.production_orders po
    JOIN product.bills_of_materials b
      ON b.parent_product_id = po.product_id
     AND b.parent_product_revision_id = po.revision_id
    JOIN product.bom_components bc ON bc.bom_id = b.bom_id
    WHERE bc.is_optional = FALSE
      AND po.actual_start_at BETWEEN DATE '2022-01-01' AND DATE '2026-12-31'
),
act_cons AS (
    SELECT COALESCE(SUM(consumed_qty), 0) AS actual_consumed_qty
    FROM analytics.mv_manufacturing_monthly
    WHERE month_start >= DATE '2022-01-01' AND month_start <= DATE '2026-12-31'
)
SELECT
    ROUND(bom_req.bom_required_qty, 2) AS bom_required_qty,
    ROUND(act_cons.actual_consumed_qty, 2) AS actual_consumed_qty,
    ROUND((act_cons.actual_consumed_qty - bom_req.bom_required_qty) * 100.0 / NULLIF(bom_req.bom_required_qty, 0), 2) AS bom_consumption_variance_pct
FROM bom_req, act_cons;
```

### 10.2 Workflow D — Cost of Poor Quality (COPQ) & % of Revenue
```sql
WITH copq AS (
    SELECT
        (SELECT COALESCE(SUM(CASE WHEN disposition_type = 'Scrap'  THEN estimated_cost ELSE 0 END), 0)
         FROM manufacturing.scrap_rework WHERE recorded_at BETWEEN DATE '2022-01-01' AND DATE '2026-12-31') AS scrap_loss,
        (SELECT COALESCE(SUM(CASE WHEN disposition_type = 'Rework' THEN estimated_cost ELSE 0 END), 0)
         FROM manufacturing.scrap_rework WHERE recorded_at BETWEEN DATE '2022-01-01' AND DATE '2026-12-31') AS rework_loss,
        (SELECT COALESCE(SUM(cr.resolution_cost), 0)
         FROM quality.complaint_resolutions cr
         JOIN quality.customer_complaints cc ON cc.customer_complaint_id = cr.customer_complaint_id
         WHERE cc.reported_at BETWEEN DATE '2022-01-01' AND DATE '2026-12-31') AS warranty_cost,
        (SELECT COALESCE(SUM(srl.returned_quantity * COALESCE(srl.unit_credit_amount, 0)), 0)
         FROM sales.sales_return_lines srl
         JOIN sales.sales_returns sr ON sr.sales_return_id = srl.sales_return_id
         WHERE sr.return_date BETWEEN DATE '2022-01-01' AND DATE '2026-12-31') AS sales_return_credits,
        (SELECT COALESCE(SUM(invoiced_amount), 0)
         FROM analytics.mv_sales_monthly
         WHERE month_start >= DATE '2022-01-01' AND month_start <= DATE '2026-12-31') AS revenue
)
SELECT
    ROUND(scrap_loss, 2) AS scrap_loss_usd,
    ROUND(rework_loss, 2) AS rework_loss_usd,
    ROUND(warranty_cost, 2) AS warranty_cost_usd,
    ROUND(sales_return_credits, 2) AS sales_return_credits_usd,
    ROUND(scrap_loss + rework_loss + warranty_cost + sales_return_credits, 2) AS total_copq_usd,
    ROUND((scrap_loss + rework_loss + warranty_cost + sales_return_credits) * 100.0 / NULLIF(revenue, 0), 2) AS copq_pct_of_revenue
FROM copq;
```

### 10.3 Workflow E — Cash Conversion Cycle (CCC)
```sql
WITH dio_calc AS (
    SELECT
        (SELECT SUM(ib.on_hand_quantity * COALESCE(c.avg_unit_cost, 0))
         FROM inventory.inventory_balances ib
         LEFT JOIN analytics.mv_product_unit_cost c ON c.product_id = ib.product_id) * 1826.0
        / NULLIF((SELECT SUM(CASE WHEN transaction_type IN ('Component issue','Customer shipment') THEN gross_value ELSE 0 END)
                  FROM analytics.mv_inventory_monthly
                  WHERE month_start >= DATE '2022-01-01' AND month_start <= DATE '2026-12-31'), 0) AS dio_days
),
ar_lag AS (
    SELECT AVG(ra.allocation_date - ci.invoice_date) AS ar_settlement_days
    FROM finance.receipt_allocations ra
    JOIN finance.customer_invoices ci ON ci.ar_invoice_id = ra.ar_invoice_id
    WHERE ci.invoice_date BETWEEN DATE '2022-01-01' AND DATE '2026-12-31'
),
ap_lag AS (
    SELECT AVG(pa.allocation_date - sb.bill_date) AS ap_settlement_days
    FROM finance.supplier_payment_allocations pa
    JOIN finance.supplier_bills sb ON sb.ap_bill_id = pa.ap_bill_id
    WHERE sb.bill_date BETWEEN DATE '2022-01-01' AND DATE '2026-12-31'
)
SELECT
    ROUND(dio_calc.dio_days, 1) AS dio_days,
    ROUND(ar_lag.ar_settlement_days, 2) AS ar_settlement_days,
    ROUND(ap_lag.ap_settlement_days, 2) AS ap_settlement_days,
    ROUND(dio_calc.dio_days + ar_lag.ar_settlement_days - ap_lag.ap_settlement_days, 1) AS cash_conversion_cycle_days
FROM dio_calc, ar_lag, ap_lag;
```
