# Source-to-KPI Mapping Document
**Platform:** Apex Mobility & Engineering Ltd. — Cross-Functional Enterprise Intelligence Platform  
**Source Database:** PostgreSQL `novatech` (10 Schemas, 112 Tables, 12,601,444 Records, Window: 2022-01-01 to 2026-12-31)  
**Functional Currency:** USD (`currency_id = 15`, `exchange_rate = 1.0`)

---

## 1. Data Integrity & BI Join Rules (Verified Against `validate.sql`)
1. **Pre-Aggregation Before Multi-Child Joins:** Child tables (`purchase_order_lines`, `goods_receipt_lines`, `supplier_invoice_lines`, `shipment_lines`, `sales_invoice_lines`, `material_consumption`, `production_outputs`, `journal_lines`) MUST be aggregated to their parent key before joining to sibling child tables to avoid Cartesian fan-out.
2. **Single Representation per Financial Measure:**
   - Revenue & Tax: `sales.sales_invoices` (mirrors `finance.customer_invoices` 1:1).
   - Receivables & Aging: `finance.customer_invoices` + `finance.receipt_allocations`.
   - Procurement Spend: `procurement.purchase_order_lines` / `procurement.supplier_invoices` (mirrors `finance.supplier_bills` 1:1).
   - General Ledger & Trial Balance: `finance.journal_lines` joined to `finance.journal_entries` & `finance.chart_of_accounts`. (Note: per dataset design, GL posts AR invoices/receipts, AP bills/payments, paid expenses, and depreciation; COGS/inventory revaluation is tracked operationally in `inventory.inventory_transactions` & `manufacturing.material_consumption`).
3. **Inventory Valuation:** Closing snapshot is `inventory.inventory_balances` (2026-12-31, 39.65M units). Historical as-of movements use cumulative signed `quantity * quantity_direction` in `inventory.inventory_transactions`. `stock_adjustments` and `cycle_count_lines` are count observations (not summed on top of `inventory_transactions`).
4. **Attendance Denominator:** `organization.employee_attendance` has 6,000,000 scheduled weekday rows (5,938,145 `Present`, 61,855 `Absent`). Attendance Rate = `Present / Total Scheduled Rows`.

---

## 2. Domain KPI Definitions

### 2.1 Executive Overview
| KPI | Formula | Source Tables | Grain / Filter |
|---|---|---|---|
| **Invoiced Revenue (USD)** | `SUM(subtotal_amount)` | `sales.sales_invoices` | `invoice_date`, `legal_entity_id` |
| **Gross Billed Total (incl. Tax)** | `SUM(total_amount)` | `sales.sales_invoices` | `invoice_date`, `legal_entity_id` |
| **Procurement Spend (PO Net)** | `SUM(ordered_quantity * unit_price * (1 - discount_percentage/100))` | `procurement.purchase_orders`, `purchase_order_lines` | `order_date`, `legal_entity_id`, `plant_id` |
| **Production Good Output (Units)** | `SUM(good_quantity)` | `manufacturing.production_outputs`, `production_orders` | `reported_at`, `plant_id`, `product_id` |
| **First-Pass / Output Yield (%)** | `SUM(good_quantity) / NULLIF(SUM(good_quantity + rejected_quantity), 0) * 100` | `manufacturing.production_outputs` | `reported_at`, `plant_id`, `product_id` |
| **Workforce Attendance Rate (%)** | `SUM(CASE WHEN attendance_status='Present' THEN 1 ELSE 0 END) / COUNT(*) * 100` | `organization.employee_attendance` | `attendance_date`, `plant_id`, `legal_entity_id` |
| **Open AR Balance (USD)** | `SUM(open_amount)` | `finance.customer_invoices` | `invoice_date`, `legal_entity_id` |
| **Open AP Balance (USD)** | `SUM(open_amount)` | `finance.supplier_bills` | `bill_date`, `legal_entity_id` |
| **Quality Cost (Scrap + Rework + Warranty)** | `SUM(scrap_rework.estimated_cost) + SUM(complaint_resolutions.resolution_cost)` | `manufacturing.scrap_rework`, `quality.complaint_resolutions` | `recorded_at` / `resolution_date` |

### 2.2 Organisation
| KPI | Formula | Source Tables |
|---|---|---|
| **Active Headcount** | `COUNT(DISTINCT employee_id)` where `employment_status='Active'` | `organization.employees` |
| **Attendance Rate (%)** | `Present Rows / Total Scheduled Rows * 100` | `organization.employee_attendance` |
| **Absenteeism Rate (%)** | `Absent Rows / Total Scheduled Rows * 100` | `organization.employee_attendance` |
| **Total Overtime Hours** | `SUM(overtime_minutes) / 60.0` | `organization.employee_attendance` |
| **Avg Overtime per Present Shift (min)** | `SUM(overtime_minutes) / NULLIF(Present Rows, 0)` | `organization.employee_attendance` |
| **Plant Capacity Baseline** | `SUM(production_capacity_units)` | `organization.plants` |

### 2.3 Product
| KPI | Formula | Source Tables |
|---|---|---|
| **Total SKUs (Make vs Buy)** | `COUNT(DISTINCT product_id)` grouped by `make_or_buy` | `product.products` |
| **Active / Superseded Revisions** | `COUNT(*)` by `revision_status` | `product.product_revisions` |
| **Avg BOM Components (Req vs Opt)** | `AVG(req_count)`, `AVG(opt_count)` per BOM | `product.bills_of_materials`, `bom_components` |
| **Avg Planned Scrap Allowance (%)** | `AVG(scrap_percentage)` | `product.bom_components` |
| **Avg Lead Time & Safety Stock** | `AVG(lead_time_days)`, `SUM(safety_stock_quantity)` | `product.product_plant_settings` |

### 2.4 Procurement
| KPI | Formula | Source Tables |
|---|---|---|
| **Total PO Spend (USD)** | `SUM(ordered_quantity * unit_price * (1 - discount_percentage/100))` | `procurement.purchase_orders`, `purchase_order_lines` |
| **PO Receipt Completion (%)** | `SUM(received_quantity) / NULLIF(SUM(ordered_quantity), 0) * 100` | `purchase_order_lines`, `goods_receipt_lines` |
| **On-Time Receipt Rate (%)** | `SUM(CASE WHEN receipt_date <= expected_delivery_date THEN 1 ELSE 0 END) / COUNT(*) * 100` | `procurement.goods_receipts`, `purchase_orders` |
| **GR Rejection Rate (%)** | `SUM(rejected_quantity) / NULLIF(SUM(received_quantity), 0) * 100` | `procurement.goods_receipt_lines` |
| **Purchase Price Variance (PPV)** | `SUM((pol.unit_price - sp.last_quoted_price) * pol.ordered_quantity)` and Invoice vs PO `SUM((sil.unit_price - pol.unit_price) * sil.invoiced_quantity)` | `purchase_order_lines`, `supplier_products`, `supplier_invoice_lines` |
| **Supplier Dependency (Top 10 Share %)** | `Top 10 Supplier Spend / Total PO Spend * 100` | `procurement.purchase_orders`, `purchase_order_lines` |
| **Avg Supplier Overall Score** | `AVG(overall_score)` | `supplier.supplier_performance_reviews` |
| **Purchase Return Value (USD)** | `SUM(return_quantity * COALESCE(estimated_unit_value, 0))` | `procurement.purchase_return_lines` |

### 2.5 Inventory
| KPI | Formula | Source Tables |
|---|---|---|
| **Closing On-Hand Units** | `SUM(on_hand_quantity)` (2026-12-31 snapshot) | `inventory.inventory_balances` |
| **Estimated Closing Inventory Value (USD)** | `SUM(ib.on_hand_quantity * p_cost.avg_unit_cost)` (weighted product unit cost from `inventory_transactions`) | `inventory.inventory_balances`, `inventory.inventory_transactions` |
| **Quarantine Stock Units & Share (%)** | `SUM(CASE WHEN w.is_quarantine_warehouse THEN on_hand_quantity ELSE 0 END)` | `inventory.inventory_balances`, `inventory.warehouses` |
| **Net Movement Volume (Period)** | `SUM(quantity * quantity_direction)` | `inventory.inventory_transactions` |
| **Cycle Count Accuracy (%)** | `100 - (SUM(ABS(variance_quantity)) / NULLIF(SUM(system_quantity), 0) * 100)` | `inventory.cycle_count_lines` |
| **Inventory Turnover (Annualized)** | `Annualized Issue Value (Component issue + Customer shipment) / Avg Inventory Value` | `inventory.inventory_transactions`, `inventory.inventory_balances` |

### 2.6 Manufacturing
| KPI | Formula | Source Tables |
|---|---|---|
| **Released vs Planned Completion (%)** | `SUM(released_quantity) / NULLIF(SUM(planned_quantity), 0) * 100` | `manufacturing.production_orders` |
| **Production Yield (%)** | `SUM(good_quantity) / NULLIF(SUM(good_quantity + rejected_quantity), 0) * 100` | `manufacturing.production_outputs` |
| **Schedule Adherence (%)** | `SUM(CASE WHEN actual_end_at <= planned_end_at THEN 1 ELSE 0 END) / COUNT(*) * 100` | `manufacturing.production_orders` |
| **Run Time Variance (%)** | `(SUM(actual_run) - SUM(std_run)) / NULLIF(SUM(std_run), 0) * 100` where `std_run = released_quantity * run_time_minutes_per_unit` | `production_order_operations`, `routing_operations`, `production_orders` |
| **Total Downtime Hours (Planned vs Unplanned)** | `SUM(downtime_minutes) / 60.0` grouped by `is_planned` | `manufacturing.downtime_events` |
| **Material Consumption Variance (%)** | `(Actual Consumed - BOM Expected Qty) / NULLIF(BOM Expected Qty, 0) * 100` | `material_consumption`, `production_orders`, `bills_of_materials`, `bom_components` |
| **Scrap & Rework Cost (USD)** | `SUM(estimated_cost)` | `manufacturing.scrap_rework` |

### 2.7 Quality
| KPI | Formula | Source Tables |
|---|---|---|
| **Final Inspection Pass Rate (%)** | `SUM(CASE WHEN inspection_result='Pass' THEN 1 ELSE 0 END) / COUNT(*) * 100` | `manufacturing.quality_inspections` |
| **Inspection Defect Rate (PPM / %)** | `SUM(rejected_quantity) / NULLIF(SUM(sample_size), 0) * 100` | `manufacturing.quality_inspections` |
| **Characteristic Spec Compliance (%)** | `SUM(CASE WHEN is_within_spec THEN 1 ELSE 0 END) / COUNT(*) * 100` | `quality.inspection_results` |
| **Total Nonconformances (Major / Minor)** | `COUNT(*)` by `severity` | `quality.quality_nonconformances` |
| **CAPA On-Time Closure (%) & Avg Days** | `AVG(EXTRACT(EPOCH FROM (completed_at - opened_at))/86400)` | `quality.corrective_actions` |
| **Customer Complaints & Warranty Cost** | `COUNT(*)`, `SUM(resolution_cost)` | `quality.customer_complaints`, `quality.complaint_resolutions` |
| **Avg Quality Audit Score** | `AVG(audit_score)` | `quality.quality_audits` |

### 2.8 Sales
| KPI | Formula | Source Tables |
|---|---|---|
| **Order Intake Value (USD)** | `SUM(total_amount)` | `sales.sales_orders` |
| **Invoiced Revenue Ex-Tax (USD)** | `SUM(subtotal_amount)` | `sales.sales_invoices` |
| **Order Fill Rate (Shipped / Ordered %)** | `SUM(shipped_quantity) / NULLIF(SUM(ordered_quantity), 0) * 100` | `sales.shipment_lines`, `sales.sales_order_lines` |
| **Unbilled Shipment Gap (Units & %)** | `SUM(shipped_quantity) - SUM(invoiced_quantity)` | `sales.shipment_lines`, `sales.sales_invoice_lines` |
| **On-Time Delivery Rate (%)** | `SUM(CASE WHEN actual_delivery_date <= expected_delivery_date THEN 1 ELSE 0 END) / COUNT(*) * 100` | `sales.shipments` |
| **Dealer Target Attainment (%)** | `Actual Sales / NULLIF(Target Revenue, 0) * 100` (2022–2025 where targets exist) | `sales.dealer_targets`, `sales.sales_orders` |
| **Sales Return Credit Value (USD)** | `SUM(returned_quantity * COALESCE(unit_credit_amount, 0))` | `sales.sales_return_lines` |

### 2.9 Finance
| KPI | Formula | Source Tables |
|---|---|---|
| **GL Revenue (USD)** | `SUM(functional_credit_amount - functional_debit_amount)` for `account_type='Revenue'` | `finance.journal_lines`, `chart_of_accounts` |
| **GL Operating & Depr. Expense (USD)** | `SUM(functional_debit_amount - functional_credit_amount)` for `account_type='Expense'` | `finance.journal_lines`, `chart_of_accounts` |
| **Approved Budget vs Expense Variance** | `Actual Expense - Approved Budget` | `finance.budgets`, `budget_lines`, `journal_lines` |
| **AR Collection Rate (%) & DSO (Days)** | `Collected / Billed * 100`; `AVG(allocation_date - invoice_date)` & `(Open AR / Annualized Revenue) * 365` | `finance.customer_invoices`, `finance.receipt_allocations` |
| **AP Settlement Rate (%) & DPO (Days)** | `Paid / Billed * 100`; `AVG(allocation_date - bill_date)` | `finance.supplier_bills`, `finance.supplier_payment_allocations` |
| **Bank Reconciliation Rate (%)** | `Matched Txns / Total Bank Txns * 100` | `finance.bank_transactions` |

---

## 3. Cross-Functional Workflows (A–F)
1. **A. Procure-to-Pay:** `purchase_orders` -> `goods_receipts` -> `goods_receipt_lines` (acceptance/rejection) -> `inventory_transactions` (Purchase receipt) -> `supplier_invoices` / `supplier_bills` -> `supplier_payments` & `supplier_payment_allocations`.
2. **B. Plan-to-Produce:** `products` + `bills_of_materials` + `bom_components` -> `inventory_balances` (component stock) -> `production_orders` -> `material_consumption` (actual vs BOM std) -> `production_order_operations` + `downtime_events` -> `production_outputs` + `quality_inspections`.
3. **C. Order-to-Cash:** `customers` -> `sales_orders` -> `inventory_reservations` / `inventory_balances` -> `shipments` -> `sales_invoices` -> `customer_invoices` -> `customer_receipts` / `receipt_allocations`.
4. **D. Quality-to-Profitability:** `production_outputs` (rejected) + `quality_inspections` (fail) + `scrap_rework` (scrap & rework cost) + `quality_dispositions` + `complaint_resolutions` (warranty cost) + `sales_return_lines` (return credits) vs `sales_invoices` revenue.
5. **E. Inventory-to-Working-Capital:** `procurement` AP spend + `inventory_balances` / `inventory_transactions` (DIO) + `sales_invoices` + `customer_invoices` (DSO) + `supplier_bills` (DPO) -> **Cash Conversion Cycle (CCC = DIO + DSO - DPO)**.
6. **F. Workforce-to-Production:** `employees` + `employee_shift_assignments` + `employee_attendance` (attendance rate, overtime hours) -> `production_order_operations` (`assigned_employee_id`, actual run/setup minutes) -> `production_outputs` (output per labor day / overtime correlation).
