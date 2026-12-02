-- ============================================================================
-- NOVATECH 360 — Complete KPI Verification SQL Queries (PostgreSQL: novatech)
-- Default window matches "All Years (2022-2026)": 2022-01-01 to 2026-12-31
-- To verify a single year (e.g. FY 2025), replace the date literals below.
-- ============================================================================

-- ----------------------------------------------------------------------------
-- 1. EXECUTIVE OVERVIEW KPIs
-- ----------------------------------------------------------------------------
WITH sales_k AS (
    SELECT COALESCE(SUM(invoiced_amount), 0) AS invoiced_rev,
           COALESCE(SUM(ordered_net_amount), 0) AS order_intake,
           COALESCE(SUM(shipped_qty), 0) AS shipped_qty,
           COALESCE(SUM(invoiced_qty), 0) AS invoiced_qty
    FROM analytics.mv_sales_monthly
    WHERE month_start >= DATE '2022-01-01' AND month_start <= DATE '2026-12-31'
),
proc_k AS (
    SELECT COALESCE(SUM(ordered_net_spend), 0) AS po_spend
    FROM analytics.mv_procurement_monthly
    WHERE month_start >= DATE '2022-01-01' AND month_start <= DATE '2026-12-31'
),
mfg_k AS (
    SELECT COALESCE(SUM(good_qty), 0) AS good_qty,
           COALESCE(SUM(rejected_qty), 0) AS rej_qty,
           COALESCE(SUM(scrap_cost + rework_cost), 0) AS scrap_rework_cost
    FROM analytics.mv_manufacturing_monthly
    WHERE month_start >= DATE '2022-01-01' AND month_start <= DATE '2026-12-31'
),
att_k AS (
    SELECT COALESCE(SUM(present_shifts), 0) AS present_shifts,
           COALESCE(SUM(scheduled_shifts), 0) AS scheduled_shifts
    FROM analytics.mv_attendance_monthly
    WHERE month_start >= DATE '2022-01-01' AND month_start <= DATE '2026-12-31'
),
ar_k AS (
    SELECT COALESCE(SUM(open_amount), 0) AS open_ar
    FROM finance.customer_invoices
    WHERE invoice_date BETWEEN DATE '2022-01-01' AND DATE '2026-12-31'
),
ap_k AS (
    SELECT COALESCE(SUM(open_amount), 0) AS open_ap
    FROM finance.supplier_bills
    WHERE bill_date BETWEEN DATE '2022-01-01' AND DATE '2026-12-31'
),
inv_k AS (
    SELECT COALESCE(SUM(ib.on_hand_quantity * COALESCE(c.avg_unit_cost, 0)), 0) AS closing_inventory_value
    FROM inventory.inventory_balances ib
    LEFT JOIN analytics.mv_product_unit_cost c ON c.product_id = ib.product_id
)
SELECT
    ROUND(sales_k.invoiced_rev, 2)                                                   AS invoiced_revenue_usd,
    ROUND(proc_k.po_spend, 2)                                                        AS procurement_spend_usd,
    mfg_k.good_qty                                                                   AS good_production_output_units,
    ROUND(mfg_k.good_qty * 100.0 / NULLIF(mfg_k.good_qty + mfg_k.rej_qty, 0), 2)     AS production_yield_pct,
    ROUND(att_k.present_shifts * 100.0 / NULLIF(att_k.scheduled_shifts, 0), 2)       AS workforce_attendance_pct,
    ROUND(ar_k.open_ar, 2)                                                           AS open_ar_usd,
    ROUND(ap_k.open_ap, 2)                                                           AS open_ap_usd,
    ROUND(inv_k.closing_inventory_value, 2)                                          AS closing_inventory_value_usd,
    ROUND((sales_k.shipped_qty - sales_k.invoiced_qty) * 100.0 / NULLIF(sales_k.shipped_qty, 0), 2) AS unbilled_shipments_pct,
    ROUND(mfg_k.scrap_rework_cost, 2)                                                AS scrap_rework_cost_usd
FROM sales_k, proc_k, mfg_k, att_k, ar_k, ap_k, inv_k;

-- ----------------------------------------------------------------------------
-- 2. ORGANISATION & WORKFORCE KPIs
-- ----------------------------------------------------------------------------
WITH emp_k AS (
    SELECT COUNT(*) AS active_workforce
    FROM organization.employees
    WHERE employment_status = 'Active'
),
plt_k AS (
    SELECT COUNT(*) AS operating_plants,
           COALESCE(SUM(production_capacity_units), 0) AS rated_plant_capacity
    FROM organization.plants
),
att_k AS (
    SELECT COALESCE(SUM(scheduled_shifts), 0) AS sched,
           COALESCE(SUM(present_shifts), 0) AS pres,
           COALESCE(SUM(absent_shifts), 0) AS abs_cnt,
           COALESCE(SUM(overtime_minutes), 0) AS ot_min
    FROM analytics.mv_attendance_monthly
    WHERE month_start >= DATE '2022-01-01' AND month_start <= DATE '2026-12-31'
)
SELECT
    emp_k.active_workforce,
    plt_k.operating_plants,
    ROUND(att_k.pres * 100.0 / NULLIF(att_k.sched, 0), 2)     AS attendance_rate_pct,
    ROUND(att_k.abs_cnt * 100.0 / NULLIF(att_k.sched, 0), 2)  AS absenteeism_rate_pct,
    ROUND(att_k.ot_min / 60.0, 1)                             AS total_overtime_hours,
    ROUND(att_k.ot_min / NULLIF(att_k.pres, 0), 2)            AS avg_overtime_min_per_shift,
    plt_k.rated_plant_capacity
FROM emp_k, plt_k, att_k;

-- ----------------------------------------------------------------------------
-- 3. PRODUCT PORTFOLIO & BOM KPIs
-- ----------------------------------------------------------------------------
WITH sku_k AS (
    SELECT COUNT(*) AS total_skus,
           SUM(CASE WHEN make_or_buy = 'Make' THEN 1 ELSE 0 END) AS manufactured_assemblies,
           SUM(CASE WHEN make_or_buy = 'Buy'  THEN 1 ELSE 0 END) AS purchased_components
    FROM product.products
),
rev_k AS (
    SELECT COUNT(*) AS released_revisions
    FROM product.product_revisions
    WHERE revision_status = 'Released'
),
bom_k AS (
    SELECT COUNT(DISTINCT b.bom_id) AS released_boms,
           SUM(CASE WHEN NOT bc.is_optional THEN 1 ELSE 0 END) AS mandatory_bom_lines,
           SUM(CASE WHEN bc.is_optional THEN 1 ELSE 0 END) AS optional_bom_lines,
           ROUND(AVG(bc.scrap_percentage), 2) AS avg_bom_scrap_pct
    FROM product.bills_of_materials b
    JOIN product.bom_components bc ON bc.bom_id = b.bom_id
    WHERE b.bom_status = 'Released'
),
mrp_k AS (
    SELECT ROUND(AVG(lead_time_days), 1) AS avg_mrp_lead_time_days,
           COALESCE(SUM(safety_stock_quantity), 0) AS total_safety_stock_target
    FROM product.product_plant_settings
)
SELECT * FROM sku_k, rev_k, bom_k, mrp_k;

-- ----------------------------------------------------------------------------
-- 4. PROCUREMENT & SUPPLIER KPIs
-- ----------------------------------------------------------------------------
WITH proc_k AS (
    SELECT COALESCE(SUM(po_count), 0) AS mv_po_category_buckets,
           (SELECT COUNT(*) FROM procurement.purchase_orders WHERE order_date BETWEEN DATE '2022-01-01' AND DATE '2026-12-31') AS distinct_purchase_orders,
           COALESCE(SUM(ordered_qty), 0) AS ordered_qty,
           COALESCE(SUM(ordered_net_spend), 0) AS po_net_spend_usd,
           COALESCE(SUM(received_qty), 0) AS received_qty,
           COALESCE(SUM(rejected_qty), 0) AS rejected_qty,
           COALESCE(SUM(late_lines), 0) AS late_lines,
           COALESCE(SUM(po_line_count), 0) AS line_count
    FROM analytics.mv_procurement_monthly
    WHERE month_start >= DATE '2022-01-01' AND month_start <= DATE '2026-12-31'
),
top10_k AS (
    SELECT COALESCE(SUM(spend_usd), 0) AS top10_spend
    FROM (
        SELECT supplier_id, SUM(ordered_net_spend) AS spend_usd
        FROM analytics.mv_procurement_monthly
        WHERE month_start >= DATE '2022-01-01' AND month_start <= DATE '2026-12-31'
        GROUP BY supplier_id
        ORDER BY spend_usd DESC
        LIMIT 10
    ) t
),
ppv_k AS (
    SELECT COALESCE(SUM((pol.unit_price - COALESCE(sp.last_quoted_price, pol.unit_price)) * pol.ordered_quantity), 0) AS quote_ppv_usd,
           COUNT(CASE WHEN ABS(pol.unit_price - COALESCE(sp.last_quoted_price, pol.unit_price)) > 0.01 THEN 1 END) AS ppv_exceptions
    FROM procurement.purchase_order_lines pol
    JOIN procurement.purchase_orders po ON po.purchase_order_id = pol.purchase_order_id
    LEFT JOIN supplier.supplier_products sp ON sp.supplier_product_id = pol.supplier_product_id
    WHERE po.order_date BETWEEN DATE '2022-01-01' AND DATE '2026-12-31'
),
perf_k AS (
    SELECT ROUND(AVG(overall_score), 2) AS avg_supplier_score,
           ROUND(AVG(quality_score), 2) AS avg_quality_score,
           ROUND(AVG(delivery_score), 2) AS avg_delivery_score,
           ROUND(AVG(cost_score), 2) AS avg_cost_score
    FROM supplier.supplier_performance_reviews
    WHERE review_period_end BETWEEN DATE '2022-01-01' AND DATE '2026-12-31'
),
ret_k AS (
    SELECT COALESCE(SUM(prl.return_quantity * COALESCE(prl.estimated_unit_value, 0)), 0) AS purchase_returns_value_usd
    FROM procurement.purchase_returns prh
    JOIN procurement.purchase_return_lines prl ON prl.purchase_return_id = prh.purchase_return_id
    WHERE prh.return_date BETWEEN DATE '2022-01-01' AND DATE '2026-12-31'
)
SELECT
    ROUND(proc_k.po_net_spend_usd, 2)                                                 AS po_net_spend_usd,
    proc_k.distinct_purchase_orders,
    proc_k.mv_po_category_buckets,
    ROUND(proc_k.received_qty * 100.0 / NULLIF(proc_k.ordered_qty, 0), 2)             AS receipt_completion_pct,
    ROUND((proc_k.line_count - proc_k.late_lines) * 100.0 / NULLIF(proc_k.line_count, 0), 2) AS on_time_receipt_pct,
    ROUND(proc_k.rejected_qty * 100.0 / NULLIF(proc_k.received_qty, 0), 2)            AS gr_rejection_rate_pct,
    ROUND(top10_k.top10_spend * 100.0 / NULLIF(proc_k.po_net_spend_usd, 0), 2)        AS top10_supplier_share_pct,
    perf_k.avg_supplier_score,
    perf_k.avg_quality_score,
    perf_k.avg_delivery_score,
    perf_k.avg_cost_score,
    ROUND(ppv_k.quote_ppv_usd, 2)                                                     AS catalogue_quote_ppv_usd,
    ppv_k.ppv_exceptions,
    ROUND(ret_k.purchase_returns_value_usd, 2)                                        AS purchase_returns_value_usd
FROM proc_k, top10_k, ppv_k, perf_k, ret_k;

-- ----------------------------------------------------------------------------
-- 5. INVENTORY & WAREHOUSE KPIs
-- ----------------------------------------------------------------------------
WITH bal_k AS (
    SELECT COALESCE(SUM(ib.on_hand_quantity), 0) AS closing_on_hand_units,
           COALESCE(SUM(ib.on_hand_quantity * COALESCE(c.avg_unit_cost, 0)), 0) AS closing_inventory_value_usd,
           COALESCE(SUM(CASE WHEN w.is_quarantine_warehouse THEN ib.on_hand_quantity ELSE 0 END), 0) AS quarantine_units
    FROM inventory.inventory_balances ib
    JOIN inventory.warehouses w ON w.warehouse_id = ib.warehouse_id
    LEFT JOIN analytics.mv_product_unit_cost c ON c.product_id = ib.product_id
),
iss_k AS (
    SELECT COALESCE(SUM(CASE WHEN transaction_type IN ('Component issue','Customer shipment') THEN gross_value ELSE 0 END), 0) AS issue_value
    FROM analytics.mv_inventory_monthly
    WHERE month_start >= DATE '2022-01-01' AND month_start <= DATE '2026-12-31'
),
cc_k AS (
    SELECT COALESCE(SUM(ccl.system_quantity), 0) AS sys_qty,
           COALESCE(SUM(ABS(ccl.variance_quantity)), 0) AS abs_var
    FROM inventory.cycle_count_lines ccl
    JOIN inventory.cycle_count_headers cch ON cch.cycle_count_id = ccl.cycle_count_id
    WHERE cch.planned_count_date BETWEEN DATE '2022-01-01' AND DATE '2026-12-31'
),
calc AS (
    SELECT bal_k.*,
           iss_k.issue_value * (365.25 / ((DATE '2026-12-31' - DATE '2022-01-01') + 1)) AS ann_issue_val,
           (1.0 - (cc_k.abs_var / NULLIF(cc_k.sys_qty, 0))) * 100.0 AS cycle_count_accuracy_pct
    FROM bal_k, iss_k, cc_k
)
SELECT
    ROUND(closing_inventory_value_usd, 2) AS closing_inventory_value_usd,
    closing_on_hand_units,
    ROUND(quarantine_units * 100.0 / NULLIF(closing_on_hand_units, 0), 2) AS quarantine_stock_share_pct,
    ROUND(ann_issue_val / NULLIF(closing_inventory_value_usd, 0), 2) AS annualized_inventory_turnover,
    ROUND(365.25 / NULLIF(ann_issue_val / NULLIF(closing_inventory_value_usd, 0), 0), 1) AS dio_days,
    ROUND(cycle_count_accuracy_pct, 2) AS cycle_count_accuracy_pct
FROM calc;

-- ----------------------------------------------------------------------------
-- 6. MANUFACTURING KPIs
-- ----------------------------------------------------------------------------
SELECT
    COALESCE(SUM(order_count), 0)                                                    AS production_orders,
    COALESCE(SUM(good_qty), 0)                                                       AS good_output_units,
    ROUND(SUM(good_qty) * 100.0 / NULLIF(SUM(good_qty + rejected_qty), 0), 2)        AS production_yield_pct,
    ROUND((SUM(actual_run_min) - SUM(std_run_min)) * 100.0 / NULLIF(SUM(std_run_min), 0), 2) AS run_time_variance_vs_std_pct,
    ROUND(SUM(unplanned_downtime_min) / 60.0, 1)                                     AS unplanned_downtime_hours,
    ROUND(SUM(consumed_cost), 2)                                                     AS material_consumption_cost_usd,
    ROUND(SUM(scrap_cost + rework_cost), 2)                                          AS scrap_and_rework_cost_usd
FROM analytics.mv_manufacturing_monthly
WHERE month_start >= DATE '2022-01-01' AND month_start <= DATE '2026-12-31';

-- ----------------------------------------------------------------------------
-- 7. QUALITY ASSURANCE KPIs
-- ----------------------------------------------------------------------------
WITH qi_k AS (
    SELECT COALESCE(SUM(inspection_count), 0) AS total_insp,
           COALESCE(SUM(pass_count), 0) AS pass_cnt
    FROM analytics.mv_quality_monthly
    WHERE month_start >= DATE '2022-01-01' AND month_start <= DATE '2026-12-31'
),
ir_k AS (
    SELECT COUNT(*) AS res_cnt,
           SUM(CASE WHEN is_within_spec THEN 1 ELSE 0 END) AS in_spec
    FROM quality.inspection_results
    WHERE inspected_at BETWEEN DATE '2022-01-01' AND DATE '2026-12-31'
),
nc_k AS (
    SELECT COUNT(*) AS nonconformances
    FROM quality.quality_nonconformances
    WHERE detected_at BETWEEN DATE '2022-01-01' AND DATE '2026-12-31'
),
ca_k AS (
    SELECT ROUND(AVG(EXTRACT(EPOCH FROM (completed_at - opened_at)) / 86400.0), 1) AS avg_capa_closure_days
    FROM quality.corrective_actions
    WHERE opened_at BETWEEN DATE '2022-01-01' AND DATE '2026-12-31'
),
cc_k AS (
    SELECT COUNT(DISTINCT cc.customer_complaint_id) AS customer_complaints,
           COALESCE(SUM(cr.resolution_cost), 0) AS complaint_resolution_cost_usd
    FROM quality.customer_complaints cc
    LEFT JOIN quality.complaint_resolutions cr ON cr.customer_complaint_id = cc.customer_complaint_id
    WHERE cc.reported_at BETWEEN DATE '2022-01-01' AND DATE '2026-12-31'
),
aud_k AS (
    SELECT ROUND(AVG(audit_score), 1) AS avg_quality_audit_score
    FROM quality.quality_audits
    WHERE planned_start_date BETWEEN DATE '2022-01-01' AND DATE '2026-12-31'
)
SELECT
    ROUND(qi_k.pass_cnt * 100.0 / NULLIF(qi_k.total_insp, 0), 2) AS final_inspection_pass_rate_pct,
    ROUND(ir_k.in_spec * 100.0 / NULLIF(ir_k.res_cnt, 0), 2)     AS characteristic_in_spec_pct,
    nc_k.nonconformances,
    ca_k.avg_capa_closure_days,
    cc_k.customer_complaints,
    ROUND(cc_k.complaint_resolution_cost_usd, 2)                 AS complaint_resolution_cost_usd,
    aud_k.avg_quality_audit_score
FROM qi_k, ir_k, nc_k, ca_k, cc_k, aud_k;

-- ----------------------------------------------------------------------------
-- 8. SALES & FULFILMENT KPIs
-- ----------------------------------------------------------------------------
WITH s_k AS (
    SELECT COALESCE(SUM(ordered_net_amount), 0) AS order_intake_usd,
           COALESCE(SUM(invoiced_amount), 0) AS invoiced_sales_revenue_usd,
           COALESCE(SUM(shipped_amount), 0) AS shipped_val_usd,
           COALESCE(SUM(ordered_qty), 0) AS ordered_qty,
           COALESCE(SUM(shipped_qty), 0) AS shipped_qty,
           COALESCE(SUM(invoiced_qty), 0) AS invoiced_qty
    FROM analytics.mv_sales_monthly
    WHERE month_start >= DATE '2022-01-01' AND month_start <= DATE '2026-12-31'
),
otd_k AS (
    SELECT COUNT(*) AS total_ship,
           SUM(CASE WHEN actual_delivery_date <= expected_delivery_date THEN 1 ELSE 0 END) AS on_time,
           ROUND(AVG(actual_delivery_date - expected_delivery_date), 2) AS avg_delivery_delta_days
    FROM sales.shipments
    WHERE shipment_date BETWEEN DATE '2022-01-01' AND DATE '2026-12-31'
),
sret_k AS (
    SELECT COALESCE(SUM(srl.returned_quantity * COALESCE(srl.unit_credit_amount, 0)), 0) AS sales_returns_credit_usd
    FROM sales.sales_returns sr
    JOIN sales.sales_return_lines srl ON srl.sales_return_id = sr.sales_return_id
    WHERE sr.return_date BETWEEN DATE '2022-01-01' AND DATE '2026-12-31'
)
SELECT
    ROUND(s_k.order_intake_usd, 2)                                           AS order_intake_usd,
    ROUND(s_k.invoiced_sales_revenue_usd, 2)                                 AS invoiced_sales_revenue_usd,
    ROUND(s_k.shipped_qty * 100.0 / NULLIF(s_k.ordered_qty, 0), 2)           AS order_fill_rate_pct,
    ROUND(s_k.invoiced_qty * 100.0 / NULLIF(s_k.shipped_qty, 0), 2)          AS shipment_billing_coverage_pct,
    ROUND(s_k.shipped_val_usd - s_k.invoiced_sales_revenue_usd, 2)           AS unbilled_shipments_value_usd,
    (s_k.shipped_qty - s_k.invoiced_qty)                                     AS unbilled_shipped_units,
    ROUND(otd_k.on_time * 100.0 / NULLIF(otd_k.total_ship, 0), 2)            AS on_time_delivery_pct,
    otd_k.avg_delivery_delta_days,
    ROUND(sret_k.sales_returns_credit_usd, 2)                                AS sales_returns_credit_usd
FROM s_k, otd_k, sret_k;

-- ----------------------------------------------------------------------------
-- 9. FINANCE, TREASURY & GENERAL LEDGER KPIs
-- ----------------------------------------------------------------------------
WITH gl_k AS (
    SELECT COALESCE(SUM(CASE WHEN account_type = 'Revenue' THEN credit_amount - debit_amount ELSE 0 END), 0) AS gl_recognized_revenue_usd,
           COALESCE(SUM(CASE WHEN account_type = 'Expense' THEN debit_amount - credit_amount ELSE 0 END), 0) AS gl_operating_and_depr_expense_usd
    FROM analytics.mv_gl_monthly
    WHERE month_start >= DATE '2022-01-01' AND month_start <= DATE '2026-12-31'
),
bud_k AS (
    SELECT COALESCE(SUM(bl.budget_amount), 0) AS approved_fy_budget_usd
    FROM finance.budget_lines bl
    JOIN finance.budgets b ON b.budget_id = bl.budget_id
    JOIN finance.fiscal_periods fp ON fp.fiscal_period_id = bl.fiscal_period_id
    WHERE b.budget_status = 'Approved' AND fp.fiscal_year BETWEEN 2022 AND 2026
),
ar_k AS (
    SELECT COALESCE(SUM(invoice_amount), 0) AS ar_billed,
           COALESCE(SUM(open_amount), 0) AS open_ar_balance_usd
    FROM finance.customer_invoices
    WHERE invoice_date BETWEEN DATE '2022-01-01' AND DATE '2026-12-31'
),
ap_k AS (
    SELECT COALESCE(SUM(open_amount), 0) AS open_ap_balance_usd
    FROM finance.supplier_bills
    WHERE bill_date BETWEEN DATE '2022-01-01' AND DATE '2026-12-31'
),
arl_k AS (
    SELECT ROUND(AVG(ra.allocation_date - ci.invoice_date), 2) AS avg_ar_settlement_days
    FROM finance.receipt_allocations ra
    JOIN finance.customer_invoices ci ON ci.ar_invoice_id = ra.ar_invoice_id
    WHERE ci.invoice_date BETWEEN DATE '2022-01-01' AND DATE '2026-12-31'
),
apl_k AS (
    SELECT ROUND(AVG(pa.allocation_date - sb.bill_date), 2) AS avg_ap_settlement_days
    FROM finance.supplier_payment_allocations pa
    JOIN finance.supplier_bills sb ON sb.ap_bill_id = pa.ap_bill_id
    WHERE sb.bill_date BETWEEN DATE '2022-01-01' AND DATE '2026-12-31'
),
bk_k AS (
    SELECT COUNT(*) AS total_txns,
           SUM(CASE WHEN matched_status = 'Matched' THEN 1 ELSE 0 END) AS matched_txns,
           COALESCE(SUM(credit_amount), 0) AS bank_inflows_usd,
           COALESCE(SUM(debit_amount), 0) AS bank_outflows_usd
    FROM finance.bank_transactions
    WHERE transaction_date BETWEEN DATE '2022-01-01' AND DATE '2026-12-31'
)
SELECT
    ROUND(gl_k.gl_recognized_revenue_usd, 2)                         AS gl_recognized_revenue_usd,
    ROUND(gl_k.gl_operating_and_depr_expense_usd, 2)                 AS gl_operating_and_depr_expense_usd,
    ROUND(bud_k.approved_fy_budget_usd, 2)                           AS approved_fy_budget_usd,
    ROUND(ar_k.open_ar_balance_usd, 2)                               AS open_ar_balance_usd,
    ROUND((ar_k.ar_billed - ar_k.open_ar_balance_usd) * 100.0 / NULLIF(ar_k.ar_billed, 0), 2) AS ar_collection_rate_pct,
    ROUND(ap_k.open_ap_balance_usd, 2)                               AS open_ap_balance_usd,
    arl_k.avg_ar_settlement_days,
    apl_k.avg_ap_settlement_days,
    ROUND(bk_k.matched_txns * 100.0 / NULLIF(bk_k.total_txns, 0), 2) AS bank_reconciliation_rate_pct,
    ROUND(bk_k.bank_inflows_usd, 2)                                  AS bank_inflows_usd,
    ROUND(bk_k.bank_outflows_usd, 2)                                 AS bank_outflows_usd
FROM gl_k, bud_k, ar_k, ap_k, arl_k, apl_k, bk_k;

-- ----------------------------------------------------------------------------
-- 10. CROSS-FUNCTIONAL WORKFLOWS (A-F) SUMMARY KPIs
-- ----------------------------------------------------------------------------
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
mfg_cf AS (
    SELECT COALESCE(SUM(consumed_qty), 0) AS actual_consumed_qty,
           ROUND((SUM(actual_run_min) - SUM(std_run_min)) * 100.0 / NULLIF(SUM(std_run_min), 0), 2) AS run_var_pct
    FROM analytics.mv_manufacturing_monthly
    WHERE month_start >= DATE '2022-01-01' AND month_start <= DATE '2026-12-31'
),
copq AS (
    SELECT
        (SELECT COALESCE(SUM(CASE WHEN disposition_type = 'Scrap'  THEN estimated_cost ELSE 0 END), 0) FROM manufacturing.scrap_rework WHERE recorded_at BETWEEN DATE '2022-01-01' AND DATE '2026-12-31') AS scrap_loss,
        (SELECT COALESCE(SUM(CASE WHEN disposition_type = 'Rework' THEN estimated_cost ELSE 0 END), 0) FROM manufacturing.scrap_rework WHERE recorded_at BETWEEN DATE '2022-01-01' AND DATE '2026-12-31') AS rework_loss,
        (SELECT COALESCE(SUM(cr.resolution_cost), 0)
         FROM quality.complaint_resolutions cr
         JOIN quality.customer_complaints cc ON cc.customer_complaint_id = cr.customer_complaint_id
         WHERE cc.reported_at BETWEEN DATE '2022-01-01' AND DATE '2026-12-31') AS warranty_cost,
        (SELECT COALESCE(SUM(srl.returned_quantity * COALESCE(srl.unit_credit_amount, 0)), 0)
         FROM sales.sales_return_lines srl
         JOIN sales.sales_returns sr ON sr.sales_return_id = srl.sales_return_id
         WHERE sr.return_date BETWEEN DATE '2022-01-01' AND DATE '2026-12-31') AS sales_return_credits,
        (SELECT COALESCE(SUM(invoiced_amount), 0) FROM analytics.mv_sales_monthly WHERE month_start >= DATE '2022-01-01' AND month_start <= DATE '2026-12-31') AS revenue
)
SELECT
    ROUND((mfg_cf.actual_consumed_qty - bom_req.bom_required_qty) * 100.0 / NULLIF(bom_req.bom_required_qty, 0), 2) AS bom_consumption_variance_pct,
    mfg_cf.run_var_pct,
    ROUND(copq.scrap_loss + copq.rework_loss + copq.warranty_cost + copq.sales_return_credits, 2) AS total_copq_usd,
    ROUND((copq.scrap_loss + copq.rework_loss + copq.warranty_cost + copq.sales_return_credits) * 100.0 / NULLIF(copq.revenue, 0), 2) AS copq_pct_of_revenue,
    ROUND(
        (
            SELECT (SUM(ib.on_hand_quantity * COALESCE(c.avg_unit_cost, 0))) * 1826.0
                   / NULLIF((SELECT SUM(CASE WHEN transaction_type IN ('Component issue','Customer shipment') THEN gross_value ELSE 0 END)
                             FROM analytics.mv_inventory_monthly
                             WHERE month_start >= DATE '2022-01-01' AND month_start <= DATE '2026-12-31'), 0)
            FROM inventory.inventory_balances ib
            LEFT JOIN analytics.mv_product_unit_cost c ON c.product_id = ib.product_id
        )
        + (SELECT AVG(ra.allocation_date - ci.invoice_date)
           FROM finance.receipt_allocations ra
           JOIN finance.customer_invoices ci ON ci.ar_invoice_id = ra.ar_invoice_id
           WHERE ci.invoice_date BETWEEN DATE '2022-01-01' AND DATE '2026-12-31')
        - (SELECT AVG(pa.allocation_date - sb.bill_date)
           FROM finance.supplier_payment_allocations pa
           JOIN finance.supplier_bills sb ON sb.ap_bill_id = pa.ap_bill_id
           WHERE sb.bill_date BETWEEN DATE '2022-01-01' AND DATE '2026-12-31'),
        1
    ) AS cash_conversion_cycle_days
FROM bom_req, mfg_cf, copq;
