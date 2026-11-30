-- Apex Mobility & Engineering Ltd. (Novatech Dataset)
-- Performance Indexes & Pre-Aggregated Analytics Materialized Views
-- Idempotent script: safe to re-run.

CREATE SCHEMA IF NOT EXISTS analytics;

-- ============================================================================
-- 1. PERFORMANCE INDEXES ON LARGE TRANSACTIONAL TABLES
-- ============================================================================

-- Organisation (6M rows)
CREATE INDEX IF NOT EXISTS idx_emp_att_date_plant ON organization.employee_attendance (attendance_date, plant_id);
CREATE INDEX IF NOT EXISTS idx_emp_att_emp_date ON organization.employee_attendance (employee_id, attendance_date);
CREATE INDEX IF NOT EXISTS idx_emp_plant_dept ON organization.employees (plant_id, department_id, legal_entity_id);

-- Inventory (1.2M txns, 180K balances, 240K cycle counts)
CREATE INDEX IF NOT EXISTS idx_inv_txn_date_prod_wh ON inventory.inventory_transactions (transaction_date, product_id, warehouse_id);
CREATE INDEX IF NOT EXISTS idx_inv_txn_type ON inventory.inventory_transactions (transaction_type, source_document_type);
CREATE INDEX IF NOT EXISTS idx_inv_bal_prod_wh ON inventory.inventory_balances (product_id, warehouse_id);
CREATE INDEX IF NOT EXISTS idx_cycle_cnt_prod ON inventory.cycle_count_lines (product_id, cycle_count_id);

-- Procurement
CREATE INDEX IF NOT EXISTS idx_po_date_ent_plant_sup ON procurement.purchase_orders (order_date, legal_entity_id, plant_id, supplier_id);
CREATE INDEX IF NOT EXISTS idx_pol_po_prod ON procurement.purchase_order_lines (purchase_order_id, product_id);
CREATE INDEX IF NOT EXISTS idx_gr_po_date ON procurement.goods_receipts (purchase_order_id, receipt_date);
CREATE INDEX IF NOT EXISTS idx_grl_po_line ON procurement.goods_receipt_lines (po_line_id, goods_receipt_id);
CREATE INDEX IF NOT EXISTS idx_sup_inv_date_sup ON procurement.supplier_invoices (invoice_date, supplier_id, purchase_order_id);
CREATE INDEX IF NOT EXISTS idx_sup_invl_po_line ON procurement.supplier_invoice_lines (po_line_id, supplier_invoice_id);

-- Manufacturing
CREATE INDEX IF NOT EXISTS idx_prod_ord_dates_plant ON manufacturing.production_orders (actual_start_at, plant_id, product_id);
CREATE INDEX IF NOT EXISTS idx_prod_ops_ord_wc ON manufacturing.production_order_operations (production_order_id, work_centre_id, assigned_employee_id);
CREATE INDEX IF NOT EXISTS idx_mat_cons_ord_prod ON manufacturing.material_consumption (production_order_id, component_product_id);
CREATE INDEX IF NOT EXISTS idx_prod_out_ord ON manufacturing.production_outputs (production_order_id, product_id);
CREATE INDEX IF NOT EXISTS idx_downtime_wc_start ON manufacturing.downtime_events (work_centre_id, downtime_start_at);
CREATE INDEX IF NOT EXISTS idx_mfg_qi_ord_ts ON manufacturing.quality_inspections (production_order_id, inspection_timestamp);
CREATE INDEX IF NOT EXISTS idx_scrap_rw_ord_ts ON manufacturing.scrap_rework (production_order_id, recorded_at);

-- Quality
CREATE INDEX IF NOT EXISTS idx_qual_lots_plant_prod ON quality.inspection_lots (plant_id, product_id, created_at);
CREATE INDEX IF NOT EXISTS idx_qual_res_lot ON quality.inspection_results (inspection_lot_id, is_within_spec);
CREATE INDEX IF NOT EXISTS idx_qual_nc_plant_dt ON quality.quality_nonconformances (plant_id, product_id, detected_at);
CREATE INDEX IF NOT EXISTS idx_qual_comp_cust_dt ON quality.customer_complaints (customer_id, product_id, reported_at);

-- Sales
CREATE INDEX IF NOT EXISTS idx_so_date_ent_cust ON sales.sales_orders (order_date, legal_entity_id, customer_id);
CREATE INDEX IF NOT EXISTS idx_sol_so_prod ON sales.sales_order_lines (sales_order_id, product_id);
CREATE INDEX IF NOT EXISTS idx_ship_so_date ON sales.shipments (sales_order_id, shipment_date, warehouse_id);
CREATE INDEX IF NOT EXISTS idx_shipl_sol ON sales.shipment_lines (sales_order_line_id, shipment_id);
CREATE INDEX IF NOT EXISTS idx_si_date_ent_cust ON sales.sales_invoices (invoice_date, legal_entity_id, customer_id);
CREATE INDEX IF NOT EXISTS idx_sil_si_prod ON sales.sales_invoice_lines (sales_invoice_id, product_id, sales_order_line_id);

-- Finance (720K journal lines, 180K journal entries)
CREATE INDEX IF NOT EXISTS idx_je_post_ent_src ON finance.journal_entries (posting_date, legal_entity_id, journal_source);
CREATE INDEX IF NOT EXISTS idx_jl_je_acct ON finance.journal_lines (journal_entry_id, account_id, cost_centre_id);
CREATE INDEX IF NOT EXISTS idx_ar_inv_ent_cust_dt ON finance.customer_invoices (legal_entity_id, customer_id, invoice_date, ar_status);
CREATE INDEX IF NOT EXISTS idx_ap_bill_ent_sup_dt ON finance.supplier_bills (legal_entity_id, supplier_id, bill_date, ap_status);

-- ============================================================================
-- 2. MATERIALIZED VIEWS FOR SUB-SECOND CROSS-FUNCTIONAL ANALYTICS
-- ============================================================================

-- A. Workforce Attendance Monthly (6M rows -> ~15K summary rows)
DROP MATERIALIZED VIEW IF EXISTS analytics.mv_attendance_monthly CASCADE;
CREATE MATERIALIZED VIEW analytics.mv_attendance_monthly AS
SELECT
    date_trunc('month', a.attendance_date)::date AS month_start,
    e.legal_entity_id,
    a.plant_id,
    e.department_id,
    d.department_type,
    a.shift_id,
    COUNT(*) AS scheduled_shifts,
    SUM(CASE WHEN a.attendance_status = 'Present' THEN 1 ELSE 0 END) AS present_shifts,
    SUM(CASE WHEN a.attendance_status = 'Absent' THEN 1 ELSE 0 END) AS absent_shifts,
    SUM(a.overtime_minutes) AS overtime_minutes,
    COUNT(DISTINCT a.employee_id) AS active_employees
FROM organization.employee_attendance a
JOIN organization.employees e ON e.employee_id = a.employee_id
JOIN organization.departments d ON d.department_id = e.department_id
GROUP BY 1, 2, 3, 4, 5, 6;

CREATE INDEX idx_mv_att_month_ent_plant ON analytics.mv_attendance_monthly (month_start, legal_entity_id, plant_id);

-- B. Product Weighted Unit Cost (from Inventory Transactions)
DROP MATERIALIZED VIEW IF EXISTS analytics.mv_product_unit_cost CASCADE;
CREATE MATERIALIZED VIEW analytics.mv_product_unit_cost AS
SELECT
    product_id,
    ROUND(AVG(unit_cost), 4) AS avg_unit_cost,
    SUM(CASE WHEN quantity_direction = 1 THEN quantity * COALESCE(unit_cost, 0) ELSE 0 END)
        / NULLIF(SUM(CASE WHEN quantity_direction = 1 THEN quantity ELSE 0 END), 0) AS weighted_in_cost
FROM inventory.inventory_transactions
WHERE unit_cost IS NOT NULL
GROUP BY product_id;

CREATE UNIQUE INDEX idx_mv_prod_cost_pk ON analytics.mv_product_unit_cost (product_id);

-- C. Inventory Movements Monthly (1.2M rows -> compact monthly cube)
DROP MATERIALIZED VIEW IF EXISTS analytics.mv_inventory_monthly CASCADE;
CREATE MATERIALIZED VIEW analytics.mv_inventory_monthly AS
SELECT
    date_trunc('month', t.transaction_date)::date AS month_start,
    pl.legal_entity_id,
    w.plant_id,
    t.warehouse_id,
    w.warehouse_type,
    p.category_id,
    t.transaction_type,
    t.quantity_direction,
    COUNT(*) AS txn_count,
    SUM(t.quantity) AS total_quantity,
    SUM(t.quantity * t.quantity_direction) AS signed_quantity,
    SUM(t.quantity * COALESCE(t.unit_cost, 0)) AS gross_value
FROM inventory.inventory_transactions t
JOIN inventory.warehouses w ON w.warehouse_id = t.warehouse_id
JOIN organization.plants pl ON pl.plant_id = w.plant_id
JOIN product.products p ON p.product_id = t.product_id
GROUP BY 1, 2, 3, 4, 5, 6, 7, 8;

CREATE INDEX idx_mv_inv_month_ent_plant ON analytics.mv_inventory_monthly (month_start, legal_entity_id, plant_id, category_id);

-- D. Procurement Monthly (Pre-aggregated at PO Line level to prevent fan-out)
DROP MATERIALIZED VIEW IF EXISTS analytics.mv_procurement_monthly CASCADE;
CREATE MATERIALIZED VIEW analytics.mv_procurement_monthly AS
WITH gr_agg AS (
    SELECT
        grl.po_line_id,
        SUM(grl.received_quantity) AS received_qty,
        SUM(grl.accepted_quantity) AS accepted_qty,
        SUM(grl.rejected_quantity) AS rejected_qty,
        MAX(gr.receipt_date) AS last_receipt_date,
        MAX(CASE WHEN gr.receipt_date > po.expected_delivery_date THEN 1 ELSE 0 END) AS has_late_receipt
    FROM procurement.goods_receipt_lines grl
    JOIN procurement.goods_receipts gr ON gr.goods_receipt_id = grl.goods_receipt_id
    JOIN procurement.purchase_order_lines pol ON pol.po_line_id = grl.po_line_id
    JOIN procurement.purchase_orders po ON po.purchase_order_id = pol.purchase_order_id
    GROUP BY grl.po_line_id
),
inv_agg AS (
    SELECT
        po_line_id,
        SUM(invoiced_quantity) AS invoiced_qty,
        SUM(line_amount) AS invoiced_net_amount,
        SUM(tax_amount) AS invoiced_tax_amount
    FROM procurement.supplier_invoice_lines
    WHERE po_line_id IS NOT NULL
    GROUP BY po_line_id
)
SELECT
    date_trunc('month', po.order_date)::date AS month_start,
    po.legal_entity_id,
    po.plant_id,
    p.category_id,
    po.supplier_id,
    po.po_status,
    COUNT(DISTINCT po.purchase_order_id) AS po_count,
    COUNT(pol.po_line_id) AS po_line_count,
    SUM(pol.ordered_quantity) AS ordered_qty,
    SUM(pol.ordered_quantity * pol.unit_price * (1 - pol.discount_percentage / 100.0)) AS ordered_net_spend,
    SUM(COALESCE(g.received_qty, 0)) AS received_qty,
    SUM(COALESCE(g.accepted_qty, 0)) AS accepted_qty,
    SUM(COALESCE(g.rejected_qty, 0)) AS rejected_qty,
    SUM(COALESCE(i.invoiced_qty, 0)) AS invoiced_qty,
    SUM(COALESCE(i.invoiced_net_amount, 0)) AS invoiced_net_amount,
    SUM(COALESCE(g.has_late_receipt, 0)) AS late_lines
FROM procurement.purchase_orders po
JOIN procurement.purchase_order_lines pol ON pol.purchase_order_id = po.purchase_order_id
JOIN product.products p ON p.product_id = pol.product_id
LEFT JOIN gr_agg g ON g.po_line_id = pol.po_line_id
LEFT JOIN inv_agg i ON i.po_line_id = pol.po_line_id
GROUP BY 1, 2, 3, 4, 5, 6;

CREATE INDEX idx_mv_proc_month_ent_plant ON analytics.mv_procurement_monthly (month_start, legal_entity_id, plant_id, category_id);

-- E. Manufacturing Monthly (Pre-aggregated per Production Order)
DROP MATERIALIZED VIEW IF EXISTS analytics.mv_manufacturing_monthly CASCADE;
CREATE MATERIALIZED VIEW analytics.mv_manufacturing_monthly AS
WITH out_agg AS (
    SELECT
        production_order_id,
        SUM(good_quantity) AS good_qty,
        SUM(rejected_quantity) AS rejected_qty,
        SUM(byproduct_quantity) AS byproduct_qty
    FROM manufacturing.production_outputs
    GROUP BY production_order_id
),
cons_agg AS (
    SELECT
        production_order_id,
        SUM(quantity_consumed) AS consumed_qty,
        SUM(quantity_consumed * COALESCE(unit_cost, 0)) AS consumed_cost
    FROM manufacturing.material_consumption
    GROUP BY production_order_id
),
ops_agg AS (
    SELECT
        poo.production_order_id,
        SUM(poo.setup_minutes_actual) AS actual_setup_min,
        SUM(poo.run_minutes_actual) AS actual_run_min,
        SUM(ro.setup_time_minutes) AS std_setup_min,
        SUM(ro.run_time_minutes_per_unit * po2.released_quantity) AS std_run_min
    FROM manufacturing.production_order_operations poo
    JOIN manufacturing.production_orders po2 ON po2.production_order_id = poo.production_order_id
    LEFT JOIN manufacturing.routing_operations ro ON ro.routing_operation_id = poo.routing_operation_id
    GROUP BY poo.production_order_id
),
sr_agg AS (
    SELECT
        production_order_id,
        SUM(CASE WHEN disposition_type = 'Scrap' THEN estimated_cost ELSE 0 END) AS scrap_cost,
        SUM(CASE WHEN disposition_type = 'Rework' THEN estimated_cost ELSE 0 END) AS rework_cost,
        SUM(CASE WHEN disposition_type = 'Scrap' THEN quantity ELSE 0 END) AS scrap_qty,
        SUM(CASE WHEN disposition_type = 'Rework' THEN quantity ELSE 0 END) AS rework_qty
    FROM manufacturing.scrap_rework
    GROUP BY production_order_id
),
dt_agg AS (
    SELECT
        production_order_id,
        SUM(COALESCE(downtime_minutes, 0)) AS total_downtime_min,
        SUM(CASE WHEN is_planned THEN COALESCE(downtime_minutes, 0) ELSE 0 END) AS planned_downtime_min,
        SUM(CASE WHEN NOT is_planned THEN COALESCE(downtime_minutes, 0) ELSE 0 END) AS unplanned_downtime_min
    FROM manufacturing.downtime_events
    WHERE production_order_id IS NOT NULL
    GROUP BY production_order_id
)
SELECT
    date_trunc('month', COALESCE(po.actual_start_at, po.planned_start_at))::date AS month_start,
    pl.legal_entity_id,
    po.plant_id,
    p.category_id,
    COUNT(*) AS order_count,
    SUM(po.planned_quantity) AS planned_qty,
    SUM(po.released_quantity) AS released_qty,
    SUM(COALESCE(o.good_qty, 0)) AS good_qty,
    SUM(COALESCE(o.rejected_qty, 0)) AS rejected_qty,
    SUM(CASE WHEN po.actual_end_at <= po.planned_end_at THEN 1 ELSE 0 END) AS on_time_orders,
    SUM(COALESCE(c.consumed_qty, 0)) AS consumed_qty,
    SUM(COALESCE(c.consumed_cost, 0)) AS consumed_cost,
    SUM(COALESCE(op.actual_setup_min, 0)) AS actual_setup_min,
    SUM(COALESCE(op.actual_run_min, 0)) AS actual_run_min,
    SUM(COALESCE(op.std_setup_min, 0)) AS std_setup_min,
    SUM(COALESCE(op.std_run_min, 0)) AS std_run_min,
    SUM(COALESCE(sr.scrap_cost, 0)) AS scrap_cost,
    SUM(COALESCE(sr.rework_cost, 0)) AS rework_cost,
    SUM(COALESCE(dt.total_downtime_min, 0)) AS total_downtime_min,
    SUM(COALESCE(dt.planned_downtime_min, 0)) AS planned_downtime_min,
    SUM(COALESCE(dt.unplanned_downtime_min, 0)) AS unplanned_downtime_min
FROM manufacturing.production_orders po
JOIN organization.plants pl ON pl.plant_id = po.plant_id
JOIN product.products p ON p.product_id = po.product_id
LEFT JOIN out_agg o ON o.production_order_id = po.production_order_id
LEFT JOIN cons_agg c ON c.production_order_id = po.production_order_id
LEFT JOIN ops_agg op ON op.production_order_id = po.production_order_id
LEFT JOIN sr_agg sr ON sr.production_order_id = po.production_order_id
LEFT JOIN dt_agg dt ON dt.production_order_id = po.production_order_id
GROUP BY 1, 2, 3, 4;

CREATE INDEX idx_mv_mfg_month_ent_plant ON analytics.mv_manufacturing_monthly (month_start, legal_entity_id, plant_id, category_id);

-- F. Sales Monthly (Pre-aggregated Sales Order Lines + Shipments + Invoices)
DROP MATERIALIZED VIEW IF EXISTS analytics.mv_sales_monthly CASCADE;
CREATE MATERIALIZED VIEW analytics.mv_sales_monthly AS
WITH ship_agg AS (
    SELECT
        sales_order_line_id,
        SUM(shipped_quantity) AS shipped_qty,
        SUM(line_amount) AS shipped_amount
    FROM sales.shipment_lines
    GROUP BY sales_order_line_id
),
inv_agg AS (
    SELECT
        sales_order_line_id,
        SUM(invoiced_quantity) AS invoiced_qty,
        SUM(line_amount) AS invoiced_amount
    FROM sales.sales_invoice_lines
    WHERE sales_order_line_id IS NOT NULL
    GROUP BY sales_order_line_id
)
SELECT
    date_trunc('month', so.order_date)::date AS month_start,
    so.legal_entity_id,
    c.customer_type,
    p.category_id,
    COUNT(DISTINCT so.sales_order_id) AS order_count,
    COUNT(sol.sales_order_line_id) AS order_line_count,
    SUM(sol.ordered_quantity) AS ordered_qty,
    SUM(sol.line_total) AS ordered_net_amount,
    SUM(COALESCE(sh.shipped_qty, 0)) AS shipped_qty,
    SUM(COALESCE(sh.shipped_amount, 0)) AS shipped_amount,
    SUM(COALESCE(iv.invoiced_qty, 0)) AS invoiced_qty,
    SUM(COALESCE(iv.invoiced_amount, 0)) AS invoiced_amount
FROM sales.sales_orders so
JOIN sales.sales_order_lines sol ON sol.sales_order_id = so.sales_order_id
JOIN sales.customers c ON c.customer_id = so.customer_id
JOIN product.products p ON p.product_id = sol.product_id
LEFT JOIN ship_agg sh ON sh.sales_order_line_id = sol.sales_order_line_id
LEFT JOIN inv_agg iv ON iv.sales_order_line_id = sol.sales_order_line_id
GROUP BY 1, 2, 3, 4;

CREATE INDEX idx_mv_sales_month_ent_cat ON analytics.mv_sales_monthly (month_start, legal_entity_id, category_id);

-- G. General Ledger Monthly (720K journal lines -> compact monthly cube)
DROP MATERIALIZED VIEW IF EXISTS analytics.mv_gl_monthly CASCADE;
CREATE MATERIALIZED VIEW analytics.mv_gl_monthly AS
SELECT
    date_trunc('month', je.posting_date)::date AS month_start,
    je.legal_entity_id,
    cc.plant_id,
    coa.account_type,
    je.journal_source,
    COUNT(DISTINCT je.journal_entry_id) AS entry_count,
    SUM(jl.functional_debit_amount) AS debit_amount,
    SUM(jl.functional_credit_amount) AS credit_amount
FROM finance.journal_entries je
JOIN finance.journal_lines jl ON jl.journal_entry_id = je.journal_entry_id
JOIN finance.chart_of_accounts coa ON coa.account_id = jl.account_id
LEFT JOIN finance.cost_centres cc ON cc.cost_centre_id = jl.cost_centre_id
GROUP BY 1, 2, 3, 4, 5;

CREATE INDEX idx_mv_gl_month_ent ON analytics.mv_gl_monthly (month_start, legal_entity_id, plant_id, account_type);

-- H. Quality Monthly Summary
DROP MATERIALIZED VIEW IF EXISTS analytics.mv_quality_monthly CASCADE;
CREATE MATERIALIZED VIEW analytics.mv_quality_monthly AS
SELECT
    date_trunc('month', qi.inspection_timestamp)::date AS month_start,
    pl.legal_entity_id,
    po.plant_id,
    p.category_id,
    COUNT(*) AS inspection_count,
    SUM(CASE WHEN qi.inspection_result = 'Pass' THEN 1 ELSE 0 END) AS pass_count,
    SUM(CASE WHEN qi.inspection_result = 'Fail' THEN 1 ELSE 0 END) AS fail_count,
    SUM(qi.sample_size) AS sample_size,
    SUM(qi.accepted_quantity) AS accepted_qty,
    SUM(qi.rejected_quantity) AS rejected_qty,
    SUM(qi.defect_count) AS defect_count
FROM manufacturing.quality_inspections qi
JOIN manufacturing.production_orders po ON po.production_order_id = qi.production_order_id
JOIN organization.plants pl ON pl.plant_id = po.plant_id
JOIN product.products p ON p.product_id = qi.product_id
GROUP BY 1, 2, 3, 4;

CREATE INDEX idx_mv_qual_month_ent_plant ON analytics.mv_quality_monthly (month_start, legal_entity_id, plant_id, category_id);

ANALYZE;
