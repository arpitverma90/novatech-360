BEGIN;
-- Reconstructed from the Novatech Excel templates. Run on an empty database.
CREATE SCHEMA master_data;
CREATE SCHEMA organization;
CREATE SCHEMA product;
CREATE SCHEMA supplier;
CREATE SCHEMA procurement;
CREATE SCHEMA inventory;
CREATE SCHEMA manufacturing;
CREATE SCHEMA quality;
CREATE SCHEMA sales;
CREATE SCHEMA finance;

CREATE TABLE master_data.countries (
    country_id BIGINT NOT NULL PRIMARY KEY,
    country_code CHAR(2) NOT NULL,
    country_name VARCHAR(100) NOT NULL,
    region VARCHAR(50),
    continent VARCHAR(50),
    is_active BOOLEAN NOT NULL,
    created_at TIMESTAMP NOT NULL,
    updated_at TIMESTAMP NOT NULL,
    UNIQUE (country_code),
    CHECK (updated_at>=created_at)
);

CREATE TABLE master_data.currencies (
    currency_id BIGINT NOT NULL PRIMARY KEY,
    currency_code CHAR(3) NOT NULL,
    currency_name VARCHAR(100) NOT NULL,
    currency_symbol VARCHAR(10),
    decimal_places SMALLINT NOT NULL,
    is_active BOOLEAN NOT NULL,
    created_at TIMESTAMP NOT NULL,
    updated_at TIMESTAMP NOT NULL,
    UNIQUE (currency_code),
    CHECK (updated_at>=created_at)
);

CREATE TABLE master_data.units_of_measure (
    uom_id BIGINT NOT NULL PRIMARY KEY,
    uom_code VARCHAR(20) NOT NULL,
    uom_name VARCHAR(100) NOT NULL,
    uom_category VARCHAR(40) NOT NULL,
    base_uom_id BIGINT,
    conversion_to_base NUMERIC(20,8) NOT NULL,
    is_base_unit BOOLEAN NOT NULL,
    is_active BOOLEAN NOT NULL,
    created_at TIMESTAMP NOT NULL,
    updated_at TIMESTAMP NOT NULL,
    UNIQUE (uom_code),
    CHECK (conversion_to_base>0),
    CHECK (updated_at>=created_at)
);

CREATE TABLE master_data.calendar (
    date_id INTEGER NOT NULL PRIMARY KEY,
    full_date DATE NOT NULL,
    day_number SMALLINT NOT NULL,
    day_name VARCHAR(10) NOT NULL,
    day_of_week SMALLINT NOT NULL,
    week_of_year SMALLINT NOT NULL,
    month_number SMALLINT NOT NULL,
    month_name VARCHAR(12) NOT NULL,
    quarter_number SMALLINT NOT NULL,
    calendar_year SMALLINT NOT NULL,
    financial_year VARCHAR(12) NOT NULL,
    financial_quarter VARCHAR(8) NOT NULL,
    is_weekend BOOLEAN NOT NULL,
    is_month_start BOOLEAN NOT NULL,
    is_month_end BOOLEAN NOT NULL,
    is_quarter_end BOOLEAN NOT NULL,
    is_year_end BOOLEAN NOT NULL,
    UNIQUE (full_date)
);

CREATE TABLE master_data.locations (
    location_id BIGINT NOT NULL PRIMARY KEY,
    location_code VARCHAR(30) NOT NULL,
    location_name VARCHAR(150) NOT NULL,
    location_type VARCHAR(40) NOT NULL,
    country_id BIGINT NOT NULL,
    state_region VARCHAR(100),
    city VARCHAR(100),
    postal_code VARCHAR(20),
    timezone_name VARCHAR(64),
    latitude NUMERIC(9,6),
    longitude NUMERIC(9,6),
    is_active BOOLEAN NOT NULL,
    created_at TIMESTAMP NOT NULL,
    updated_at TIMESTAMP NOT NULL,
    UNIQUE (location_code),
    CHECK (updated_at>=created_at)
);

CREATE TABLE master_data.exchange_rates (
    rate_id BIGINT NOT NULL PRIMARY KEY,
    from_currency_id BIGINT NOT NULL,
    to_currency_id BIGINT NOT NULL,
    rate_date DATE NOT NULL,
    rate_type VARCHAR(20) NOT NULL,
    exchange_rate NUMERIC(20,10) NOT NULL,
    rate_source VARCHAR(80) NOT NULL,
    created_at TIMESTAMP NOT NULL,
    UNIQUE (from_currency_id,to_currency_id,rate_date,rate_type),
    CHECK (exchange_rate>0),
    CHECK (from_currency_id<>to_currency_id)
);

CREATE TABLE organization.legal_entities (
    legal_entity_id BIGINT NOT NULL PRIMARY KEY,
    entity_code VARCHAR(20) NOT NULL,
    entity_name VARCHAR(150) NOT NULL,
    country_id BIGINT NOT NULL,
    functional_currency_id BIGINT NOT NULL,
    registration_number VARCHAR(60),
    tax_registration_number VARCHAR(60),
    incorporation_date DATE,
    entity_status VARCHAR(20) NOT NULL,
    created_at TIMESTAMP NOT NULL,
    updated_at TIMESTAMP NOT NULL,
    UNIQUE (entity_code),
    CHECK (updated_at>=created_at)
);

CREATE TABLE organization.plants (
    plant_id BIGINT NOT NULL PRIMARY KEY,
    plant_code VARCHAR(30) NOT NULL,
    plant_name VARCHAR(150) NOT NULL,
    legal_entity_id BIGINT NOT NULL,
    location_id BIGINT NOT NULL,
    plant_type VARCHAR(30) NOT NULL,
    production_capacity_units NUMERIC(18,2),
    capacity_uom_id BIGINT,
    opening_date DATE,
    plant_status VARCHAR(20) NOT NULL,
    created_at TIMESTAMP NOT NULL,
    updated_at TIMESTAMP NOT NULL,
    UNIQUE (plant_code),
    CHECK (updated_at>=created_at)
);

CREATE TABLE organization.departments (
    department_id BIGINT NOT NULL PRIMARY KEY,
    department_code VARCHAR(30) NOT NULL,
    department_name VARCHAR(120) NOT NULL,
    legal_entity_id BIGINT NOT NULL,
    parent_department_id BIGINT,
    department_type VARCHAR(30) NOT NULL,
    is_active BOOLEAN NOT NULL,
    created_at TIMESTAMP NOT NULL,
    updated_at TIMESTAMP NOT NULL,
    UNIQUE (department_code),
    CHECK (updated_at>=created_at)
);

CREATE TABLE organization.employees (
    employee_id BIGINT NOT NULL PRIMARY KEY,
    employee_number VARCHAR(30) NOT NULL,
    legal_entity_id BIGINT NOT NULL,
    department_id BIGINT NOT NULL,
    plant_id BIGINT,
    work_location_id BIGINT NOT NULL,
    manager_employee_id BIGINT,
    first_name VARCHAR(80) NOT NULL,
    middle_name VARCHAR(80),
    last_name VARCHAR(80) NOT NULL,
    work_email VARCHAR(160),
    employment_type VARCHAR(20) NOT NULL,
    job_title VARCHAR(120) NOT NULL,
    grade_code VARCHAR(20),
    hire_date DATE NOT NULL,
    termination_date DATE,
    employment_status VARCHAR(20) NOT NULL,
    created_at TIMESTAMP NOT NULL,
    updated_at TIMESTAMP NOT NULL,
    UNIQUE (employee_number),
    CHECK (updated_at>=created_at)
);

CREATE TABLE organization.shifts (
    shift_id BIGINT NOT NULL PRIMARY KEY,
    shift_code VARCHAR(20) NOT NULL,
    shift_name VARCHAR(80) NOT NULL,
    start_time TIME NOT NULL,
    end_time TIME NOT NULL,
    break_minutes SMALLINT NOT NULL,
    crosses_midnight BOOLEAN NOT NULL,
    is_active BOOLEAN NOT NULL,
    UNIQUE (shift_code)
);

CREATE TABLE organization.employee_shift_assignments (
    assignment_id BIGINT NOT NULL PRIMARY KEY,
    employee_id BIGINT NOT NULL,
    shift_id BIGINT NOT NULL,
    plant_id BIGINT,
    effective_from DATE NOT NULL,
    effective_to DATE,
    assignment_status VARCHAR(20) NOT NULL,
    created_at TIMESTAMP NOT NULL,
    UNIQUE (employee_id,effective_from),
    CHECK (effective_to>=effective_from),
    CHECK (effective_to IS NULL OR effective_to>=effective_from)
);

CREATE TABLE organization.employee_attendance (
    attendance_id BIGINT NOT NULL PRIMARY KEY,
    employee_id BIGINT NOT NULL,
    attendance_date DATE NOT NULL,
    shift_id BIGINT,
    plant_id BIGINT,
    attendance_status VARCHAR(20) NOT NULL,
    check_in_at TIMESTAMP,
    check_out_at TIMESTAMP,
    overtime_minutes INTEGER NOT NULL,
    source_system VARCHAR(40) NOT NULL,
    created_at TIMESTAMP NOT NULL,
    UNIQUE (employee_id,attendance_date),
    CHECK (check_out_at>=check_in_at),
    CHECK (overtime_minutes>=0)
);

CREATE TABLE product.product_categories (
    category_id BIGINT NOT NULL PRIMARY KEY,
    category_code VARCHAR(30) NOT NULL,
    category_name VARCHAR(120) NOT NULL,
    parent_category_id BIGINT,
    category_description TEXT,
    is_active BOOLEAN NOT NULL,
    created_at TIMESTAMP NOT NULL,
    UNIQUE (category_code)
);

CREATE TABLE product.product_families (
    family_id BIGINT NOT NULL PRIMARY KEY,
    family_code VARCHAR(30) NOT NULL,
    family_name VARCHAR(120) NOT NULL,
    category_id BIGINT NOT NULL,
    family_description TEXT,
    is_active BOOLEAN NOT NULL,
    created_at TIMESTAMP NOT NULL,
    UNIQUE (family_code)
);

CREATE TABLE product.products (
    product_id BIGINT NOT NULL PRIMARY KEY,
    product_code VARCHAR(40) NOT NULL,
    product_name VARCHAR(180) NOT NULL,
    product_description TEXT,
    category_id BIGINT NOT NULL,
    family_id BIGINT,
    product_type VARCHAR(30) NOT NULL,
    base_uom_id BIGINT NOT NULL,
    inventory_item BOOLEAN NOT NULL,
    lot_controlled BOOLEAN NOT NULL,
    serial_controlled BOOLEAN NOT NULL,
    make_or_buy VARCHAR(10) NOT NULL,
    lifecycle_status VARCHAR(20) NOT NULL,
    launch_date DATE,
    discontinue_date DATE,
    created_at TIMESTAMP NOT NULL,
    updated_at TIMESTAMP NOT NULL,
    UNIQUE (product_code),
    CHECK (updated_at>=created_at)
);

CREATE TABLE product.product_revisions (
    product_revision_id BIGINT NOT NULL PRIMARY KEY,
    product_id BIGINT NOT NULL,
    revision_code VARCHAR(20) NOT NULL,
    revision_description TEXT,
    effective_from DATE NOT NULL,
    effective_to DATE,
    revision_status VARCHAR(20) NOT NULL,
    approved_by_employee_id BIGINT,
    approved_at TIMESTAMP,
    created_at TIMESTAMP NOT NULL,
    UNIQUE (product_id,revision_code),
    CHECK (effective_to>=effective_from)
);

CREATE TABLE product.product_attributes (
    attribute_id BIGINT NOT NULL PRIMARY KEY,
    attribute_code VARCHAR(40) NOT NULL,
    attribute_name VARCHAR(120) NOT NULL,
    data_type VARCHAR(20) NOT NULL,
    uom_id BIGINT,
    is_required BOOLEAN NOT NULL,
    is_active BOOLEAN NOT NULL,
    created_at TIMESTAMP NOT NULL,
    UNIQUE (attribute_code)
);

CREATE TABLE product.product_attribute_values (
    product_attribute_value_id BIGINT NOT NULL PRIMARY KEY,
    product_id BIGINT NOT NULL,
    product_revision_id BIGINT,
    attribute_id BIGINT NOT NULL,
    value_text TEXT,
    value_number NUMERIC(20,6),
    value_boolean BOOLEAN,
    value_date DATE,
    created_at TIMESTAMP NOT NULL,
    UNIQUE (product_revision_id,attribute_id)
);

CREATE TABLE product.bills_of_materials (
    bom_id BIGINT NOT NULL PRIMARY KEY,
    bom_code VARCHAR(40) NOT NULL,
    parent_product_id BIGINT NOT NULL,
    parent_product_revision_id BIGINT,
    bom_version VARCHAR(20) NOT NULL,
    bom_type VARCHAR(20) NOT NULL,
    output_quantity NUMERIC(18,6) NOT NULL,
    output_uom_id BIGINT NOT NULL,
    effective_from DATE NOT NULL,
    effective_to DATE,
    bom_status VARCHAR(20) NOT NULL,
    created_at TIMESTAMP NOT NULL,
    updated_at TIMESTAMP NOT NULL,
    UNIQUE (bom_code),
    CHECK (effective_to>=effective_from),
    CHECK (updated_at>=created_at)
);

CREATE TABLE product.bom_components (
    bom_component_id BIGINT NOT NULL PRIMARY KEY,
    bom_id BIGINT NOT NULL,
    line_number INTEGER NOT NULL,
    component_product_id BIGINT NOT NULL,
    component_product_revision_id BIGINT,
    quantity_per_output NUMERIC(18,6) NOT NULL,
    component_uom_id BIGINT NOT NULL,
    scrap_percentage NUMERIC(7,4) NOT NULL,
    issue_method VARCHAR(20) NOT NULL,
    is_optional BOOLEAN NOT NULL,
    created_at TIMESTAMP NOT NULL,
    UNIQUE (bom_id,line_number),
    CHECK (scrap_percentage BETWEEN 0 AND 100)
);

CREATE TABLE product.product_plant_settings (
    product_plant_setting_id BIGINT NOT NULL PRIMARY KEY,
    product_id BIGINT NOT NULL,
    plant_id BIGINT NOT NULL,
    planning_method VARCHAR(20) NOT NULL,
    make_or_buy VARCHAR(10) NOT NULL,
    lead_time_days INTEGER NOT NULL,
    minimum_order_quantity NUMERIC(18,6) NOT NULL,
    safety_stock_quantity NUMERIC(18,6) NOT NULL,
    preferred_supplier_id BIGINT,
    is_active BOOLEAN NOT NULL,
    created_at TIMESTAMP NOT NULL,
    updated_at TIMESTAMP NOT NULL,
    UNIQUE (product_id,plant_id),
    CHECK (updated_at>=created_at)
);

CREATE TABLE supplier.supplier_categories (
    supplier_category_id BIGINT NOT NULL PRIMARY KEY,
    category_code VARCHAR(30) NOT NULL,
    category_name VARCHAR(120) NOT NULL,
    parent_category_id BIGINT,
    category_description TEXT,
    is_active BOOLEAN NOT NULL,
    created_at TIMESTAMP NOT NULL,
    UNIQUE (category_code)
);

CREATE TABLE supplier.suppliers (
    supplier_id BIGINT NOT NULL PRIMARY KEY,
    supplier_code VARCHAR(40) NOT NULL,
    supplier_name VARCHAR(180) NOT NULL,
    supplier_legal_name VARCHAR(200),
    supplier_category_id BIGINT NOT NULL,
    country_id BIGINT NOT NULL,
    tax_registration_number VARCHAR(80),
    registration_number VARCHAR(80),
    supplier_type VARCHAR(25) NOT NULL,
    supplier_status VARCHAR(20) NOT NULL,
    risk_rating VARCHAR(15),
    onboarding_date DATE,
    approval_date DATE,
    approved_by_employee_id BIGINT,
    website_url VARCHAR(250),
    created_at TIMESTAMP NOT NULL,
    updated_at TIMESTAMP NOT NULL,
    UNIQUE (supplier_code),
    CHECK (updated_at>=created_at)
);

CREATE TABLE supplier.supplier_sites (
    supplier_site_id BIGINT NOT NULL PRIMARY KEY,
    supplier_id BIGINT NOT NULL,
    site_code VARCHAR(30) NOT NULL,
    site_name VARCHAR(150) NOT NULL,
    location_id BIGINT,
    address_line_1 VARCHAR(180),
    address_line_2 VARCHAR(180),
    city VARCHAR(100),
    state_region VARCHAR(100),
    postal_code VARCHAR(30),
    country_id BIGINT NOT NULL,
    site_type VARCHAR(25) NOT NULL,
    is_primary BOOLEAN NOT NULL,
    is_active BOOLEAN NOT NULL,
    created_at TIMESTAMP NOT NULL
);

CREATE TABLE supplier.supplier_contacts (
    supplier_contact_id BIGINT NOT NULL PRIMARY KEY,
    supplier_id BIGINT NOT NULL,
    supplier_site_id BIGINT,
    first_name VARCHAR(80) NOT NULL,
    last_name VARCHAR(80) NOT NULL,
    job_title VARCHAR(120),
    department_name VARCHAR(100),
    email VARCHAR(160),
    phone VARCHAR(40),
    contact_role VARCHAR(25) NOT NULL,
    is_primary BOOLEAN NOT NULL,
    is_active BOOLEAN NOT NULL,
    created_at TIMESTAMP NOT NULL
);

CREATE TABLE supplier.supplier_certifications (
    supplier_certification_id BIGINT NOT NULL PRIMARY KEY,
    supplier_id BIGINT NOT NULL,
    certification_type VARCHAR(60) NOT NULL,
    certification_number VARCHAR(100),
    issuing_body VARCHAR(150),
    issue_date DATE,
    expiry_date DATE,
    certification_status VARCHAR(20) NOT NULL,
    document_reference VARCHAR(250),
    verified_by_employee_id BIGINT,
    verified_at TIMESTAMP,
    created_at TIMESTAMP NOT NULL,
    CHECK (expiry_date>=issue_date)
);

CREATE TABLE supplier.supplier_products (
    supplier_product_id BIGINT NOT NULL PRIMARY KEY,
    supplier_id BIGINT NOT NULL,
    product_id BIGINT NOT NULL,
    supplier_product_code VARCHAR(60),
    supplier_product_description VARCHAR(180),
    purchase_uom_id BIGINT NOT NULL,
    minimum_order_quantity NUMERIC(18,6) NOT NULL,
    standard_lead_time_days INTEGER NOT NULL,
    last_quoted_price NUMERIC(20,6),
    price_currency_id BIGINT,
    valid_from DATE,
    valid_to DATE,
    is_preferred BOOLEAN NOT NULL,
    supplier_product_status VARCHAR(20) NOT NULL,
    created_at TIMESTAMP NOT NULL,
    updated_at TIMESTAMP NOT NULL,
    UNIQUE (supplier_id,product_id),
    CHECK (valid_to>=valid_from),
    CHECK (updated_at>=created_at)
);

CREATE TABLE supplier.supplier_performance_reviews (
    supplier_performance_review_id BIGINT NOT NULL PRIMARY KEY,
    supplier_id BIGINT NOT NULL,
    review_period_start DATE NOT NULL,
    review_period_end DATE NOT NULL,
    plant_id BIGINT,
    quality_score NUMERIC(5,2),
    delivery_score NUMERIC(5,2),
    cost_score NUMERIC(5,2),
    service_score NUMERIC(5,2),
    overall_score NUMERIC(5,2),
    review_status VARCHAR(20) NOT NULL,
    reviewed_by_employee_id BIGINT,
    review_comments TEXT,
    created_at TIMESTAMP NOT NULL
);

CREATE TABLE supplier.supplier_risk_assessments (
    supplier_risk_assessment_id BIGINT NOT NULL PRIMARY KEY,
    supplier_id BIGINT NOT NULL,
    assessment_date DATE NOT NULL,
    risk_category VARCHAR(30) NOT NULL,
    risk_level VARCHAR(15) NOT NULL,
    risk_score NUMERIC(5,2),
    mitigation_action TEXT,
    assessment_status VARCHAR(20) NOT NULL,
    assessed_by_employee_id BIGINT,
    next_review_date DATE,
    created_at TIMESTAMP NOT NULL
);

CREATE TABLE procurement.purchase_requisitions (
    requisition_id BIGINT NOT NULL PRIMARY KEY,
    requisition_number VARCHAR(40) NOT NULL,
    legal_entity_id BIGINT NOT NULL,
    plant_id BIGINT NOT NULL,
    requested_by_employee_id BIGINT NOT NULL,
    requisition_date DATE NOT NULL,
    required_by_date DATE,
    requisition_status VARCHAR(20) NOT NULL,
    priority VARCHAR(15) NOT NULL,
    business_justification TEXT,
    approved_by_employee_id BIGINT,
    approved_at TIMESTAMP,
    created_at TIMESTAMP NOT NULL,
    updated_at TIMESTAMP NOT NULL,
    UNIQUE (requisition_number),
    CHECK (updated_at>=created_at)
);

CREATE TABLE procurement.purchase_requisition_lines (
    requisition_line_id BIGINT NOT NULL PRIMARY KEY,
    requisition_id BIGINT NOT NULL,
    line_number INTEGER NOT NULL,
    product_id BIGINT NOT NULL,
    requested_quantity NUMERIC(18,6) NOT NULL,
    requested_uom_id BIGINT NOT NULL,
    estimated_unit_price NUMERIC(20,6),
    estimated_currency_id BIGINT,
    preferred_supplier_id BIGINT,
    line_status VARCHAR(20) NOT NULL,
    created_at TIMESTAMP NOT NULL,
    UNIQUE (requisition_id,line_number)
);

CREATE TABLE procurement.purchase_orders (
    purchase_order_id BIGINT NOT NULL PRIMARY KEY,
    po_number VARCHAR(40) NOT NULL,
    legal_entity_id BIGINT NOT NULL,
    plant_id BIGINT NOT NULL,
    supplier_id BIGINT NOT NULL,
    supplier_site_id BIGINT,
    order_date DATE NOT NULL,
    expected_delivery_date DATE,
    payment_terms VARCHAR(60),
    incoterm_code VARCHAR(10),
    order_currency_id BIGINT NOT NULL,
    exchange_rate_to_functional NUMERIC(20,10) NOT NULL,
    po_status VARCHAR(20) NOT NULL,
    buyer_employee_id BIGINT NOT NULL,
    approved_by_employee_id BIGINT,
    approved_at TIMESTAMP,
    source_requisition_id BIGINT,
    header_notes TEXT,
    created_at TIMESTAMP NOT NULL,
    updated_at TIMESTAMP NOT NULL,
    UNIQUE (po_number),
    CHECK (exchange_rate_to_functional>0),
    CHECK (updated_at>=created_at)
);

CREATE TABLE procurement.purchase_order_lines (
    po_line_id BIGINT NOT NULL PRIMARY KEY,
    purchase_order_id BIGINT NOT NULL,
    line_number INTEGER NOT NULL,
    product_id BIGINT NOT NULL,
    supplier_product_id BIGINT,
    ordered_quantity NUMERIC(18,6) NOT NULL,
    order_uom_id BIGINT NOT NULL,
    unit_price NUMERIC(20,6) NOT NULL,
    discount_percentage NUMERIC(7,4) NOT NULL,
    tax_percentage NUMERIC(7,4) NOT NULL,
    promised_delivery_date DATE,
    line_status VARCHAR(20) NOT NULL,
    created_at TIMESTAMP NOT NULL,
    UNIQUE (purchase_order_id,line_number),
    CHECK (discount_percentage BETWEEN 0 AND 100),
    CHECK (tax_percentage BETWEEN 0 AND 100)
);

CREATE TABLE procurement.goods_receipts (
    goods_receipt_id BIGINT NOT NULL PRIMARY KEY,
    receipt_number VARCHAR(40) NOT NULL,
    purchase_order_id BIGINT NOT NULL,
    plant_id BIGINT NOT NULL,
    receipt_date DATE NOT NULL,
    received_by_employee_id BIGINT NOT NULL,
    supplier_delivery_note VARCHAR(80),
    receipt_status VARCHAR(20) NOT NULL,
    inspection_required BOOLEAN NOT NULL,
    receipt_notes TEXT,
    created_at TIMESTAMP NOT NULL,
    UNIQUE (receipt_number)
);

CREATE TABLE procurement.goods_receipt_lines (
    goods_receipt_line_id BIGINT NOT NULL PRIMARY KEY,
    goods_receipt_id BIGINT NOT NULL,
    po_line_id BIGINT NOT NULL,
    received_quantity NUMERIC(18,6) NOT NULL,
    accepted_quantity NUMERIC(18,6) NOT NULL,
    rejected_quantity NUMERIC(18,6) NOT NULL,
    receipt_uom_id BIGINT NOT NULL,
    batch_lot_number VARCHAR(80),
    expiry_date DATE,
    inspection_status VARCHAR(20) NOT NULL,
    created_at TIMESTAMP NOT NULL,
    CHECK (received_quantity=accepted_quantity+rejected_quantity)
);

CREATE TABLE procurement.supplier_invoices (
    supplier_invoice_id BIGINT NOT NULL PRIMARY KEY,
    supplier_id BIGINT NOT NULL,
    purchase_order_id BIGINT,
    supplier_invoice_number VARCHAR(80) NOT NULL,
    invoice_date DATE NOT NULL,
    due_date DATE,
    invoice_currency_id BIGINT NOT NULL,
    invoice_amount NUMERIC(20,6) NOT NULL,
    tax_amount NUMERIC(20,6) NOT NULL,
    invoice_status VARCHAR(20) NOT NULL,
    matched_by_employee_id BIGINT,
    matched_at TIMESTAMP,
    created_at TIMESTAMP NOT NULL,
    CHECK (due_date>=invoice_date)
);

CREATE TABLE procurement.supplier_invoice_lines (
    supplier_invoice_line_id BIGINT NOT NULL PRIMARY KEY,
    supplier_invoice_id BIGINT NOT NULL,
    invoice_line_number INTEGER NOT NULL,
    po_line_id BIGINT,
    product_id BIGINT,
    invoiced_quantity NUMERIC(18,6),
    invoice_uom_id BIGINT,
    unit_price NUMERIC(20,6),
    line_amount NUMERIC(20,6) NOT NULL,
    tax_amount NUMERIC(20,6) NOT NULL,
    created_at TIMESTAMP NOT NULL,
    UNIQUE (supplier_invoice_id,invoice_line_number)
);

CREATE TABLE procurement.purchase_returns (
    purchase_return_id BIGINT NOT NULL PRIMARY KEY,
    return_number VARCHAR(40) NOT NULL,
    supplier_id BIGINT NOT NULL,
    purchase_order_id BIGINT,
    goods_receipt_id BIGINT,
    return_date DATE NOT NULL,
    return_reason VARCHAR(30) NOT NULL,
    return_status VARCHAR(20) NOT NULL,
    initiated_by_employee_id BIGINT NOT NULL,
    approved_by_employee_id BIGINT,
    return_notes TEXT,
    created_at TIMESTAMP NOT NULL,
    UNIQUE (return_number)
);

CREATE TABLE procurement.purchase_return_lines (
    purchase_return_line_id BIGINT NOT NULL PRIMARY KEY,
    purchase_return_id BIGINT NOT NULL,
    goods_receipt_line_id BIGINT,
    po_line_id BIGINT,
    product_id BIGINT NOT NULL,
    return_quantity NUMERIC(18,6) NOT NULL,
    return_uom_id BIGINT NOT NULL,
    estimated_unit_value NUMERIC(20,6),
    created_at TIMESTAMP NOT NULL
);

CREATE TABLE inventory.warehouses (
    warehouse_id BIGINT NOT NULL PRIMARY KEY,
    warehouse_code VARCHAR(30) NOT NULL,
    warehouse_name VARCHAR(150) NOT NULL,
    plant_id BIGINT NOT NULL,
    location_id BIGINT,
    warehouse_type VARCHAR(25) NOT NULL,
    warehouse_status VARCHAR(20) NOT NULL,
    is_quarantine_warehouse BOOLEAN NOT NULL,
    created_at TIMESTAMP NOT NULL,
    updated_at TIMESTAMP NOT NULL,
    UNIQUE (warehouse_code),
    CHECK (updated_at>=created_at)
);

CREATE TABLE inventory.storage_locations (
    storage_location_id BIGINT NOT NULL PRIMARY KEY,
    warehouse_id BIGINT NOT NULL,
    location_code VARCHAR(40) NOT NULL,
    location_name VARCHAR(120) NOT NULL,
    zone_code VARCHAR(30),
    aisle_code VARCHAR(30),
    rack_code VARCHAR(30),
    bin_code VARCHAR(30),
    storage_location_type VARCHAR(25) NOT NULL,
    capacity_quantity NUMERIC(18,6),
    capacity_uom_id BIGINT,
    is_active BOOLEAN NOT NULL,
    created_at TIMESTAMP NOT NULL,
    UNIQUE (warehouse_id,location_code)
);

CREATE TABLE inventory.inventory_lots (
    inventory_lot_id BIGINT NOT NULL PRIMARY KEY,
    product_id BIGINT NOT NULL,
    lot_number VARCHAR(80) NOT NULL,
    supplier_id BIGINT,
    manufacture_date DATE,
    expiry_date DATE,
    quality_status VARCHAR(20) NOT NULL,
    created_at TIMESTAMP NOT NULL,
    UNIQUE (lot_number)
);

CREATE TABLE inventory.inventory_balances (
    inventory_balance_id BIGINT NOT NULL PRIMARY KEY,
    product_id BIGINT NOT NULL,
    warehouse_id BIGINT NOT NULL,
    storage_location_id BIGINT,
    inventory_lot_id BIGINT,
    on_hand_quantity NUMERIC(20,6) NOT NULL,
    reserved_quantity NUMERIC(20,6) NOT NULL,
    allocated_quantity NUMERIC(20,6) NOT NULL,
    damaged_quantity NUMERIC(20,6) NOT NULL,
    inventory_uom_id BIGINT NOT NULL,
    last_counted_at TIMESTAMP,
    updated_at TIMESTAMP NOT NULL,
    UNIQUE (product_id,warehouse_id,storage_location_id,inventory_lot_id),
    CHECK (on_hand_quantity>=0),
    CHECK (reserved_quantity+allocated_quantity+damaged_quantity<=on_hand_quantity)
);

CREATE TABLE inventory.inventory_transactions (
    inventory_transaction_id BIGINT NOT NULL PRIMARY KEY,
    transaction_number VARCHAR(50) NOT NULL,
    transaction_type VARCHAR(30) NOT NULL,
    transaction_date TIMESTAMP NOT NULL,
    product_id BIGINT NOT NULL,
    warehouse_id BIGINT NOT NULL,
    storage_location_id BIGINT,
    inventory_lot_id BIGINT,
    quantity NUMERIC(20,6) NOT NULL,
    quantity_direction SMALLINT NOT NULL,
    transaction_uom_id BIGINT NOT NULL,
    unit_cost NUMERIC(20,6),
    cost_currency_id BIGINT,
    source_document_type VARCHAR(30),
    source_document_id BIGINT,
    source_document_line_id BIGINT,
    performed_by_employee_id BIGINT,
    transaction_reference VARCHAR(100),
    created_at TIMESTAMP NOT NULL,
    UNIQUE (transaction_number),
    CHECK (quantity_direction IN (-1,1)),
    CHECK (quantity>0)
);

CREATE TABLE inventory.stock_transfers (
    stock_transfer_id BIGINT NOT NULL PRIMARY KEY,
    transfer_number VARCHAR(50) NOT NULL,
    transfer_date TIMESTAMP NOT NULL,
    from_warehouse_id BIGINT NOT NULL,
    to_warehouse_id BIGINT NOT NULL,
    transfer_status VARCHAR(20) NOT NULL,
    requested_by_employee_id BIGINT NOT NULL,
    approved_by_employee_id BIGINT,
    dispatched_at TIMESTAMP,
    received_at TIMESTAMP,
    transfer_notes TEXT,
    created_at TIMESTAMP NOT NULL,
    UNIQUE (transfer_number)
);

CREATE TABLE inventory.stock_transfer_lines (
    stock_transfer_line_id BIGINT NOT NULL PRIMARY KEY,
    stock_transfer_id BIGINT NOT NULL,
    line_number INTEGER NOT NULL,
    product_id BIGINT NOT NULL,
    inventory_lot_id BIGINT,
    from_storage_location_id BIGINT,
    to_storage_location_id BIGINT,
    transfer_quantity NUMERIC(20,6) NOT NULL,
    transfer_uom_id BIGINT NOT NULL,
    received_quantity NUMERIC(20,6) NOT NULL,
    created_at TIMESTAMP NOT NULL,
    UNIQUE (stock_transfer_id,line_number)
);

CREATE TABLE inventory.stock_adjustments (
    stock_adjustment_id BIGINT NOT NULL PRIMARY KEY,
    adjustment_number VARCHAR(50) NOT NULL,
    adjustment_date TIMESTAMP NOT NULL,
    warehouse_id BIGINT NOT NULL,
    product_id BIGINT NOT NULL,
    storage_location_id BIGINT,
    inventory_lot_id BIGINT,
    system_quantity NUMERIC(20,6) NOT NULL,
    counted_quantity NUMERIC(20,6) NOT NULL,
    adjustment_quantity NUMERIC(20,6),
    adjustment_reason VARCHAR(30) NOT NULL,
    adjustment_status VARCHAR(20) NOT NULL,
    counted_by_employee_id BIGINT NOT NULL,
    approved_by_employee_id BIGINT,
    created_at TIMESTAMP NOT NULL,
    UNIQUE (adjustment_number),
    CHECK (adjustment_quantity=counted_quantity-system_quantity)
);

CREATE TABLE inventory.inventory_reservations (
    inventory_reservation_id BIGINT NOT NULL PRIMARY KEY,
    reservation_number VARCHAR(50) NOT NULL,
    product_id BIGINT NOT NULL,
    warehouse_id BIGINT NOT NULL,
    storage_location_id BIGINT,
    inventory_lot_id BIGINT,
    reserved_quantity NUMERIC(20,6) NOT NULL,
    reservation_uom_id BIGINT NOT NULL,
    source_document_type VARCHAR(30) NOT NULL,
    source_document_id BIGINT NOT NULL,
    reservation_status VARCHAR(20) NOT NULL,
    reserved_at TIMESTAMP NOT NULL,
    expires_at TIMESTAMP,
    created_by_employee_id BIGINT,
    UNIQUE (reservation_number)
);

CREATE TABLE inventory.cycle_count_headers (
    cycle_count_id BIGINT NOT NULL PRIMARY KEY,
    count_number VARCHAR(50) NOT NULL,
    warehouse_id BIGINT NOT NULL,
    planned_count_date DATE NOT NULL,
    count_status VARCHAR(20) NOT NULL,
    count_type VARCHAR(20) NOT NULL,
    assigned_to_employee_id BIGINT,
    approved_by_employee_id BIGINT,
    completed_at TIMESTAMP,
    created_at TIMESTAMP NOT NULL,
    UNIQUE (count_number)
);

CREATE TABLE inventory.cycle_count_lines (
    cycle_count_line_id BIGINT NOT NULL PRIMARY KEY,
    cycle_count_id BIGINT NOT NULL,
    product_id BIGINT NOT NULL,
    storage_location_id BIGINT,
    inventory_lot_id BIGINT,
    system_quantity NUMERIC(20,6) NOT NULL,
    counted_quantity NUMERIC(20,6),
    variance_quantity NUMERIC(20,6),
    count_status VARCHAR(20) NOT NULL,
    counted_by_employee_id BIGINT,
    counted_at TIMESTAMP,
    created_at TIMESTAMP NOT NULL,
    CHECK (variance_quantity=counted_quantity-system_quantity)
);

CREATE TABLE manufacturing.work_centres (
    work_centre_id BIGINT NOT NULL PRIMARY KEY,
    work_centre_code VARCHAR(30) NOT NULL,
    work_centre_name VARCHAR(120) NOT NULL,
    plant_id BIGINT NOT NULL,
    work_centre_type VARCHAR(40) NOT NULL,
    capacity_uom_id BIGINT,
    standard_capacity_per_day NUMERIC(14,3),
    shift_count SMALLINT NOT NULL,
    is_active BOOLEAN NOT NULL,
    created_at TIMESTAMP NOT NULL,
    UNIQUE (work_centre_code)
);

CREATE TABLE manufacturing.machines (
    machine_id BIGINT NOT NULL PRIMARY KEY,
    machine_code VARCHAR(40) NOT NULL,
    machine_name VARCHAR(120) NOT NULL,
    work_centre_id BIGINT NOT NULL,
    manufacturer VARCHAR(100),
    model_number VARCHAR(80),
    commissioned_date DATE,
    rated_capacity_per_hour NUMERIC(14,3),
    capacity_uom_id BIGINT,
    machine_status VARCHAR(25) NOT NULL,
    created_at TIMESTAMP NOT NULL,
    UNIQUE (machine_code)
);

CREATE TABLE manufacturing.production_routings (
    routing_id BIGINT NOT NULL PRIMARY KEY,
    routing_code VARCHAR(40) NOT NULL,
    product_id BIGINT NOT NULL,
    revision_id BIGINT NOT NULL,
    plant_id BIGINT NOT NULL,
    routing_version VARCHAR(20) NOT NULL,
    effective_from DATE NOT NULL,
    effective_to DATE,
    is_default BOOLEAN NOT NULL,
    routing_status VARCHAR(20) NOT NULL,
    created_at TIMESTAMP NOT NULL,
    UNIQUE (routing_code),
    CHECK (effective_to>=effective_from)
);

CREATE TABLE manufacturing.routing_operations (
    routing_operation_id BIGINT NOT NULL PRIMARY KEY,
    routing_id BIGINT NOT NULL,
    operation_number INTEGER NOT NULL,
    operation_name VARCHAR(120) NOT NULL,
    work_centre_id BIGINT NOT NULL,
    setup_time_minutes NUMERIC(12,2) NOT NULL,
    run_time_minutes_per_unit NUMERIC(12,4) NOT NULL,
    queue_time_minutes NUMERIC(12,2) NOT NULL,
    is_subcontracted BOOLEAN NOT NULL,
    created_at TIMESTAMP NOT NULL,
    UNIQUE (routing_id,operation_number)
);

CREATE TABLE manufacturing.production_orders (
    production_order_id BIGINT NOT NULL PRIMARY KEY,
    production_order_number VARCHAR(40) NOT NULL,
    product_id BIGINT NOT NULL,
    revision_id BIGINT NOT NULL,
    plant_id BIGINT NOT NULL,
    routing_id BIGINT,
    output_warehouse_id BIGINT NOT NULL,
    planned_quantity NUMERIC(16,3) NOT NULL,
    released_quantity NUMERIC(16,3) NOT NULL,
    planned_start_at TIMESTAMP NOT NULL,
    planned_end_at TIMESTAMP NOT NULL,
    actual_start_at TIMESTAMP,
    actual_end_at TIMESTAMP,
    order_status VARCHAR(25) NOT NULL,
    priority SMALLINT NOT NULL,
    created_by_employee_id BIGINT,
    created_at TIMESTAMP NOT NULL,
    UNIQUE (production_order_number),
    CHECK (planned_end_at>=planned_start_at),
    CHECK (actual_end_at>=actual_start_at)
);

CREATE TABLE manufacturing.production_order_operations (
    production_order_operation_id BIGINT NOT NULL PRIMARY KEY,
    production_order_id BIGINT NOT NULL,
    routing_operation_id BIGINT,
    operation_number INTEGER NOT NULL,
    work_centre_id BIGINT NOT NULL,
    machine_id BIGINT,
    assigned_employee_id BIGINT,
    planned_start_at TIMESTAMP,
    planned_end_at TIMESTAMP,
    actual_start_at TIMESTAMP,
    actual_end_at TIMESTAMP,
    setup_minutes_actual NUMERIC(12,2) NOT NULL,
    run_minutes_actual NUMERIC(14,2) NOT NULL,
    operation_status VARCHAR(25) NOT NULL,
    UNIQUE (production_order_id,operation_number),
    CHECK (planned_end_at>=planned_start_at),
    CHECK (actual_end_at>=actual_start_at)
);

CREATE TABLE manufacturing.material_consumption (
    material_consumption_id BIGINT NOT NULL PRIMARY KEY,
    production_order_id BIGINT NOT NULL,
    production_order_operation_id BIGINT,
    component_product_id BIGINT NOT NULL,
    warehouse_id BIGINT NOT NULL,
    lot_id BIGINT,
    inventory_transaction_id BIGINT,
    consumption_timestamp TIMESTAMP NOT NULL,
    quantity_consumed NUMERIC(16,3) NOT NULL,
    uom_id BIGINT NOT NULL,
    unit_cost NUMERIC(18,6),
    currency_id BIGINT,
    consumption_type VARCHAR(25) NOT NULL,
    created_at TIMESTAMP NOT NULL
);

CREATE TABLE manufacturing.production_outputs (
    production_output_id BIGINT NOT NULL PRIMARY KEY,
    production_order_id BIGINT NOT NULL,
    production_order_operation_id BIGINT,
    product_id BIGINT NOT NULL,
    warehouse_id BIGINT NOT NULL,
    lot_id BIGINT,
    inventory_transaction_id BIGINT,
    reported_at TIMESTAMP NOT NULL,
    good_quantity NUMERIC(16,3) NOT NULL,
    rejected_quantity NUMERIC(16,3) NOT NULL,
    byproduct_quantity NUMERIC(16,3) NOT NULL,
    uom_id BIGINT NOT NULL,
    output_type VARCHAR(25) NOT NULL,
    created_at TIMESTAMP NOT NULL
);

CREATE TABLE manufacturing.downtime_events (
    downtime_event_id BIGINT NOT NULL PRIMARY KEY,
    machine_id BIGINT,
    work_centre_id BIGINT NOT NULL,
    production_order_id BIGINT,
    production_order_operation_id BIGINT,
    downtime_start_at TIMESTAMP NOT NULL,
    downtime_end_at TIMESTAMP,
    downtime_category VARCHAR(30) NOT NULL,
    reason_code VARCHAR(40),
    downtime_minutes NUMERIC(14,2),
    is_planned BOOLEAN NOT NULL,
    comments TEXT,
    reported_by_employee_id BIGINT,
    created_at TIMESTAMP NOT NULL
);

CREATE TABLE manufacturing.quality_inspections (
    quality_inspection_id BIGINT NOT NULL PRIMARY KEY,
    production_order_id BIGINT NOT NULL,
    production_order_operation_id BIGINT,
    product_id BIGINT NOT NULL,
    lot_id BIGINT,
    inspector_employee_id BIGINT,
    inspection_timestamp TIMESTAMP NOT NULL,
    inspection_stage VARCHAR(25) NOT NULL,
    sample_size NUMERIC(14,3) NOT NULL,
    accepted_quantity NUMERIC(14,3) NOT NULL,
    rejected_quantity NUMERIC(14,3) NOT NULL,
    defect_count INTEGER NOT NULL,
    inspection_result VARCHAR(20) NOT NULL,
    defect_code VARCHAR(40),
    remarks TEXT,
    created_at TIMESTAMP NOT NULL,
    CHECK (sample_size=accepted_quantity+rejected_quantity)
);

CREATE TABLE manufacturing.scrap_rework (
    scrap_rework_id BIGINT NOT NULL PRIMARY KEY,
    production_order_id BIGINT NOT NULL,
    production_order_operation_id BIGINT,
    product_id BIGINT NOT NULL,
    lot_id BIGINT,
    recorded_at TIMESTAMP NOT NULL,
    quantity NUMERIC(16,3) NOT NULL,
    uom_id BIGINT NOT NULL,
    disposition_type VARCHAR(20) NOT NULL,
    reason_code VARCHAR(40) NOT NULL,
    estimated_cost NUMERIC(18,2),
    currency_id BIGINT,
    approved_by_employee_id BIGINT,
    comments TEXT,
    created_at TIMESTAMP NOT NULL
);

CREATE TABLE quality.inspection_plans (
    inspection_plan_id BIGINT NOT NULL PRIMARY KEY,
    inspection_plan_code VARCHAR(40) NOT NULL,
    plan_name VARCHAR(150) NOT NULL,
    product_id BIGINT,
    product_category_id BIGINT,
    supplier_id BIGINT,
    plant_id BIGINT,
    inspection_stage VARCHAR(25) NOT NULL,
    sampling_method VARCHAR(30) NOT NULL,
    aql_level NUMERIC(5,2),
    effective_from DATE NOT NULL,
    effective_to DATE,
    plan_status VARCHAR(20) NOT NULL,
    created_at TIMESTAMP NOT NULL,
    UNIQUE (inspection_plan_code),
    CHECK (effective_to>=effective_from)
);

CREATE TABLE quality.inspection_characteristics (
    inspection_characteristic_id BIGINT NOT NULL PRIMARY KEY,
    inspection_plan_id BIGINT NOT NULL,
    characteristic_code VARCHAR(40) NOT NULL,
    characteristic_name VARCHAR(150) NOT NULL,
    measurement_type VARCHAR(20) NOT NULL,
    uom_id BIGINT,
    lower_spec_limit NUMERIC(18,6),
    target_value NUMERIC(18,6),
    upper_spec_limit NUMERIC(18,6),
    attribute_pass_criteria TEXT,
    is_critical BOOLEAN NOT NULL,
    sequence_number INTEGER NOT NULL,
    created_at TIMESTAMP NOT NULL,
    CHECK (lower_spec_limit<=target_value AND target_value<=upper_spec_limit)
);

CREATE TABLE quality.inspection_lots (
    inspection_lot_id BIGINT NOT NULL PRIMARY KEY,
    inspection_lot_number VARCHAR(45) NOT NULL,
    inspection_plan_id BIGINT NOT NULL,
    source_type VARCHAR(25) NOT NULL,
    source_document_id BIGINT NOT NULL,
    source_line_id BIGINT,
    product_id BIGINT NOT NULL,
    supplier_id BIGINT,
    plant_id BIGINT NOT NULL,
    lot_id BIGINT,
    quantity_to_inspect NUMERIC(16,3) NOT NULL,
    uom_id BIGINT NOT NULL,
    created_at TIMESTAMP NOT NULL,
    inspection_lot_status VARCHAR(25) NOT NULL,
    UNIQUE (inspection_lot_number)
);

CREATE TABLE quality.inspection_results (
    inspection_result_id BIGINT NOT NULL PRIMARY KEY,
    inspection_lot_id BIGINT NOT NULL,
    inspection_characteristic_id BIGINT NOT NULL,
    sample_number INTEGER NOT NULL,
    measured_value NUMERIC(18,6),
    attribute_result VARCHAR(20),
    is_within_spec BOOLEAN,
    defect_code VARCHAR(40),
    inspected_by_employee_id BIGINT,
    inspected_at TIMESTAMP NOT NULL,
    remarks TEXT
);

CREATE TABLE quality.quality_nonconformances (
    nonconformance_id BIGINT NOT NULL PRIMARY KEY,
    nonconformance_number VARCHAR(45) NOT NULL,
    inspection_lot_id BIGINT,
    inspection_result_id BIGINT,
    production_order_id BIGINT,
    product_id BIGINT NOT NULL,
    supplier_id BIGINT,
    plant_id BIGINT,
    lot_id BIGINT,
    nonconformance_source VARCHAR(25) NOT NULL,
    severity VARCHAR(15) NOT NULL,
    detected_at TIMESTAMP NOT NULL,
    quantity_affected NUMERIC(16,3),
    uom_id BIGINT,
    description TEXT NOT NULL,
    nonconformance_status VARCHAR(25) NOT NULL,
    created_at TIMESTAMP NOT NULL,
    UNIQUE (nonconformance_number)
);

CREATE TABLE quality.quality_dispositions (
    quality_disposition_id BIGINT NOT NULL PRIMARY KEY,
    nonconformance_id BIGINT NOT NULL,
    disposition_date TIMESTAMP NOT NULL,
    disposition_type VARCHAR(25) NOT NULL,
    disposition_quantity NUMERIC(16,3) NOT NULL,
    uom_id BIGINT NOT NULL,
    approved_by_employee_id BIGINT,
    estimated_cost NUMERIC(18,2),
    currency_id BIGINT,
    comments TEXT,
    created_at TIMESTAMP NOT NULL
);

CREATE TABLE quality.corrective_actions (
    corrective_action_id BIGINT NOT NULL PRIMARY KEY,
    action_number VARCHAR(45) NOT NULL,
    nonconformance_id BIGINT,
    action_type VARCHAR(20) NOT NULL,
    problem_statement TEXT NOT NULL,
    root_cause_category VARCHAR(40),
    root_cause_detail TEXT,
    action_owner_employee_id BIGINT,
    opened_at TIMESTAMP NOT NULL,
    due_at TIMESTAMP NOT NULL,
    completed_at TIMESTAMP,
    effectiveness_due_at TIMESTAMP,
    effectiveness_result VARCHAR(20),
    action_status VARCHAR(25) NOT NULL,
    created_at TIMESTAMP NOT NULL,
    UNIQUE (action_number)
);

CREATE TABLE quality.customer_complaints (
    customer_complaint_id BIGINT NOT NULL PRIMARY KEY,
    complaint_number VARCHAR(45) NOT NULL,
    customer_id BIGINT NOT NULL,
    dealer_id BIGINT,
    product_id BIGINT NOT NULL,
    product_serial_number VARCHAR(80),
    lot_id BIGINT,
    sales_order_id BIGINT,
    reported_at TIMESTAMP NOT NULL,
    failure_date DATE,
    complaint_category VARCHAR(40) NOT NULL,
    severity VARCHAR(15) NOT NULL,
    description TEXT NOT NULL,
    warranty_claim BOOLEAN NOT NULL,
    complaint_status VARCHAR(25) NOT NULL,
    resolved_at TIMESTAMP,
    created_at TIMESTAMP NOT NULL,
    UNIQUE (complaint_number)
);

CREATE TABLE quality.complaint_resolutions (
    complaint_resolution_id BIGINT NOT NULL PRIMARY KEY,
    customer_complaint_id BIGINT NOT NULL,
    resolution_date TIMESTAMP NOT NULL,
    resolution_type VARCHAR(30) NOT NULL,
    resolution_cost NUMERIC(18,2),
    currency_id BIGINT,
    responsible_employee_id BIGINT,
    customer_satisfaction_score NUMERIC(4,2),
    resolution_notes TEXT,
    created_at TIMESTAMP NOT NULL
);

CREATE TABLE quality.quality_audits (
    quality_audit_id BIGINT NOT NULL PRIMARY KEY,
    audit_number VARCHAR(45) NOT NULL,
    audit_type VARCHAR(25) NOT NULL,
    plant_id BIGINT,
    supplier_id BIGINT,
    audit_lead_employee_id BIGINT,
    planned_start_date DATE NOT NULL,
    actual_start_date DATE,
    actual_end_date DATE,
    audit_score NUMERIC(5,2),
    findings_count INTEGER NOT NULL,
    major_findings_count INTEGER NOT NULL,
    audit_status VARCHAR(20) NOT NULL,
    created_at TIMESTAMP NOT NULL,
    UNIQUE (audit_number)
);

CREATE TABLE quality.quality_audit_findings (
    audit_finding_id BIGINT NOT NULL PRIMARY KEY,
    quality_audit_id BIGINT NOT NULL,
    finding_number VARCHAR(30) NOT NULL,
    finding_category VARCHAR(35) NOT NULL,
    severity VARCHAR(15) NOT NULL,
    finding_description TEXT NOT NULL,
    corrective_action_id BIGINT,
    due_date DATE,
    finding_status VARCHAR(20) NOT NULL,
    created_at TIMESTAMP NOT NULL
);

CREATE TABLE sales.customers (
    customer_id BIGINT NOT NULL PRIMARY KEY,
    customer_code VARCHAR(40) NOT NULL,
    customer_name VARCHAR(180) NOT NULL,
    customer_type VARCHAR(25) NOT NULL,
    country_id BIGINT NOT NULL,
    billing_city VARCHAR(100),
    billing_postal_code VARCHAR(20),
    default_currency_id BIGINT NOT NULL,
    credit_limit NUMERIC(18,2),
    payment_terms_days SMALLINT NOT NULL,
    customer_status VARCHAR(20) NOT NULL,
    created_at TIMESTAMP NOT NULL,
    UNIQUE (customer_code)
);

CREATE TABLE sales.customer_sites (
    customer_site_id BIGINT NOT NULL PRIMARY KEY,
    customer_id BIGINT NOT NULL,
    site_code VARCHAR(40) NOT NULL,
    site_name VARCHAR(150) NOT NULL,
    site_type VARCHAR(20) NOT NULL,
    address_line_1 VARCHAR(200) NOT NULL,
    address_line_2 VARCHAR(200),
    city VARCHAR(100) NOT NULL,
    state_region VARCHAR(100),
    postal_code VARCHAR(20),
    country_id BIGINT NOT NULL,
    is_default BOOLEAN NOT NULL,
    is_active BOOLEAN NOT NULL,
    created_at TIMESTAMP NOT NULL
);

CREATE TABLE sales.customer_contacts (
    customer_contact_id BIGINT NOT NULL PRIMARY KEY,
    customer_id BIGINT NOT NULL,
    customer_site_id BIGINT,
    first_name VARCHAR(80) NOT NULL,
    last_name VARCHAR(80),
    job_title VARCHAR(100),
    email VARCHAR(180),
    phone VARCHAR(40),
    contact_role VARCHAR(30) NOT NULL,
    is_primary BOOLEAN NOT NULL,
    is_active BOOLEAN NOT NULL,
    created_at TIMESTAMP NOT NULL
);

CREATE TABLE sales.dealers (
    dealer_id BIGINT NOT NULL PRIMARY KEY,
    dealer_code VARCHAR(40) NOT NULL,
    dealer_name VARCHAR(180) NOT NULL,
    parent_dealer_id BIGINT,
    customer_id BIGINT,
    country_id BIGINT NOT NULL,
    territory_code VARCHAR(40),
    dealer_tier VARCHAR(20),
    appointment_date DATE,
    dealer_status VARCHAR(20) NOT NULL,
    created_at TIMESTAMP NOT NULL,
    UNIQUE (dealer_code)
);

CREATE TABLE sales.sales_representatives (
    sales_representative_id BIGINT NOT NULL PRIMARY KEY,
    employee_id BIGINT,
    representative_code VARCHAR(40) NOT NULL,
    representative_name VARCHAR(150) NOT NULL,
    manager_representative_id BIGINT,
    territory_code VARCHAR(40),
    commission_plan_code VARCHAR(40),
    is_active BOOLEAN NOT NULL,
    created_at TIMESTAMP NOT NULL
);

CREATE TABLE sales.sales_quotations (
    quotation_id BIGINT NOT NULL PRIMARY KEY,
    quotation_number VARCHAR(45) NOT NULL,
    customer_id BIGINT NOT NULL,
    customer_site_id BIGINT,
    dealer_id BIGINT,
    sales_representative_id BIGINT,
    legal_entity_id BIGINT NOT NULL,
    quotation_date DATE NOT NULL,
    valid_until_date DATE NOT NULL,
    currency_id BIGINT NOT NULL,
    exchange_rate NUMERIC(18,8) NOT NULL,
    quotation_status VARCHAR(20) NOT NULL,
    subtotal_amount NUMERIC(18,2) NOT NULL,
    discount_amount NUMERIC(18,2) NOT NULL,
    tax_amount NUMERIC(18,2) NOT NULL,
    total_amount NUMERIC(18,2) NOT NULL,
    created_at TIMESTAMP NOT NULL,
    UNIQUE (quotation_number),
    CHECK (exchange_rate>0)
);

CREATE TABLE sales.sales_quotation_lines (
    quotation_line_id BIGINT NOT NULL PRIMARY KEY,
    quotation_id BIGINT NOT NULL,
    line_number INTEGER NOT NULL,
    product_id BIGINT NOT NULL,
    quoted_quantity NUMERIC(16,3) NOT NULL,
    uom_id BIGINT NOT NULL,
    unit_price NUMERIC(18,4) NOT NULL,
    discount_percent NUMERIC(7,4) NOT NULL,
    tax_percent NUMERIC(7,4) NOT NULL,
    line_total NUMERIC(18,2) NOT NULL,
    requested_delivery_date DATE,
    UNIQUE (quotation_id,line_number),
    CHECK (discount_percent BETWEEN 0 AND 100),
    CHECK (tax_percent BETWEEN 0 AND 100)
);

CREATE TABLE sales.sales_orders (
    sales_order_id BIGINT NOT NULL PRIMARY KEY,
    sales_order_number VARCHAR(45) NOT NULL,
    customer_id BIGINT NOT NULL,
    customer_site_id BIGINT,
    dealer_id BIGINT,
    quotation_id BIGINT,
    sales_representative_id BIGINT,
    legal_entity_id BIGINT NOT NULL,
    order_date DATE NOT NULL,
    requested_delivery_date DATE,
    promised_delivery_date DATE,
    currency_id BIGINT NOT NULL,
    exchange_rate NUMERIC(18,8) NOT NULL,
    order_status VARCHAR(25) NOT NULL,
    subtotal_amount NUMERIC(18,2) NOT NULL,
    discount_amount NUMERIC(18,2) NOT NULL,
    tax_amount NUMERIC(18,2) NOT NULL,
    freight_amount NUMERIC(18,2) NOT NULL,
    total_amount NUMERIC(18,2) NOT NULL,
    created_at TIMESTAMP NOT NULL,
    UNIQUE (sales_order_number),
    CHECK (exchange_rate>0)
);

CREATE TABLE sales.sales_order_lines (
    sales_order_line_id BIGINT NOT NULL PRIMARY KEY,
    sales_order_id BIGINT NOT NULL,
    line_number INTEGER NOT NULL,
    product_id BIGINT NOT NULL,
    product_revision_id BIGINT,
    ordered_quantity NUMERIC(16,3) NOT NULL,
    uom_id BIGINT NOT NULL,
    unit_price NUMERIC(18,4) NOT NULL,
    discount_percent NUMERIC(7,4) NOT NULL,
    tax_percent NUMERIC(7,4) NOT NULL,
    line_total NUMERIC(18,2) NOT NULL,
    requested_delivery_date DATE,
    promised_delivery_date DATE,
    line_status VARCHAR(25) NOT NULL,
    UNIQUE (sales_order_id,line_number),
    CHECK (discount_percent BETWEEN 0 AND 100),
    CHECK (tax_percent BETWEEN 0 AND 100)
);

CREATE TABLE sales.shipments (
    shipment_id BIGINT NOT NULL PRIMARY KEY,
    shipment_number VARCHAR(45) NOT NULL,
    sales_order_id BIGINT NOT NULL,
    customer_id BIGINT NOT NULL,
    customer_site_id BIGINT,
    warehouse_id BIGINT NOT NULL,
    legal_entity_id BIGINT NOT NULL,
    shipment_date DATE NOT NULL,
    expected_delivery_date DATE,
    actual_delivery_date DATE,
    carrier_name VARCHAR(120),
    tracking_number VARCHAR(100),
    shipment_status VARCHAR(25) NOT NULL,
    freight_cost NUMERIC(18,2),
    freight_currency_id BIGINT,
    created_at TIMESTAMP NOT NULL,
    UNIQUE (shipment_number)
);

CREATE TABLE sales.shipment_lines (
    shipment_line_id BIGINT NOT NULL PRIMARY KEY,
    shipment_id BIGINT NOT NULL,
    sales_order_line_id BIGINT NOT NULL,
    product_id BIGINT NOT NULL,
    lot_id BIGINT,
    shipped_quantity NUMERIC(16,3) NOT NULL,
    uom_id BIGINT NOT NULL,
    unit_price NUMERIC(18,4) NOT NULL,
    line_amount NUMERIC(18,2) NOT NULL
);

CREATE TABLE sales.sales_invoices (
    sales_invoice_id BIGINT NOT NULL PRIMARY KEY,
    invoice_number VARCHAR(45) NOT NULL,
    customer_id BIGINT NOT NULL,
    customer_site_id BIGINT,
    sales_order_id BIGINT,
    shipment_id BIGINT,
    legal_entity_id BIGINT NOT NULL,
    invoice_date DATE NOT NULL,
    due_date DATE NOT NULL,
    currency_id BIGINT NOT NULL,
    exchange_rate NUMERIC(18,8) NOT NULL,
    subtotal_amount NUMERIC(18,2) NOT NULL,
    tax_amount NUMERIC(18,2) NOT NULL,
    total_amount NUMERIC(18,2) NOT NULL,
    invoice_status VARCHAR(20) NOT NULL,
    created_at TIMESTAMP NOT NULL,
    UNIQUE (invoice_number),
    CHECK (exchange_rate>0),
    CHECK (due_date>=invoice_date)
);

CREATE TABLE sales.sales_invoice_lines (
    sales_invoice_line_id BIGINT NOT NULL PRIMARY KEY,
    sales_invoice_id BIGINT NOT NULL,
    sales_order_line_id BIGINT,
    shipment_line_id BIGINT,
    product_id BIGINT NOT NULL,
    invoiced_quantity NUMERIC(16,3) NOT NULL,
    uom_id BIGINT NOT NULL,
    unit_price NUMERIC(18,4) NOT NULL,
    line_amount NUMERIC(18,2) NOT NULL
);

CREATE TABLE sales.customer_payments (
    customer_payment_id BIGINT NOT NULL PRIMARY KEY,
    payment_reference VARCHAR(60) NOT NULL,
    customer_id BIGINT NOT NULL,
    legal_entity_id BIGINT NOT NULL,
    payment_date DATE NOT NULL,
    currency_id BIGINT NOT NULL,
    exchange_rate NUMERIC(18,8) NOT NULL,
    payment_amount NUMERIC(18,2) NOT NULL,
    payment_method VARCHAR(25) NOT NULL,
    bank_reference VARCHAR(100),
    payment_status VARCHAR(20) NOT NULL,
    created_at TIMESTAMP NOT NULL,
    UNIQUE (payment_reference),
    CHECK (exchange_rate>0)
);

CREATE TABLE sales.payment_allocations (
    payment_allocation_id BIGINT NOT NULL PRIMARY KEY,
    customer_payment_id BIGINT NOT NULL,
    sales_invoice_id BIGINT NOT NULL,
    allocated_amount NUMERIC(18,2) NOT NULL,
    allocation_date DATE NOT NULL,
    created_at TIMESTAMP NOT NULL
);

CREATE TABLE sales.sales_returns (
    sales_return_id BIGINT NOT NULL PRIMARY KEY,
    return_number VARCHAR(45) NOT NULL,
    customer_id BIGINT NOT NULL,
    sales_order_id BIGINT,
    sales_invoice_id BIGINT,
    shipment_id BIGINT,
    return_date DATE NOT NULL,
    return_reason VARCHAR(40) NOT NULL,
    return_status VARCHAR(25) NOT NULL,
    created_at TIMESTAMP NOT NULL,
    UNIQUE (return_number)
);

CREATE TABLE sales.sales_return_lines (
    sales_return_line_id BIGINT NOT NULL PRIMARY KEY,
    sales_return_id BIGINT NOT NULL,
    sales_order_line_id BIGINT,
    product_id BIGINT NOT NULL,
    lot_id BIGINT,
    returned_quantity NUMERIC(16,3) NOT NULL,
    uom_id BIGINT NOT NULL,
    unit_credit_amount NUMERIC(18,4),
    return_disposition VARCHAR(25) NOT NULL
);

CREATE TABLE sales.dealer_targets (
    dealer_target_id BIGINT NOT NULL PRIMARY KEY,
    dealer_id BIGINT NOT NULL,
    target_period_start DATE NOT NULL,
    target_period_end DATE NOT NULL,
    product_id BIGINT,
    target_quantity NUMERIC(16,3),
    target_revenue NUMERIC(18,2),
    currency_id BIGINT,
    created_at TIMESTAMP NOT NULL
);

CREATE TABLE sales.dealer_commissions (
    dealer_commission_id BIGINT NOT NULL PRIMARY KEY,
    dealer_id BIGINT NOT NULL,
    sales_order_id BIGINT,
    sales_invoice_id BIGINT,
    commission_period_start DATE NOT NULL,
    commission_period_end DATE NOT NULL,
    commission_base_amount NUMERIC(18,2) NOT NULL,
    commission_rate_percent NUMERIC(7,4) NOT NULL,
    commission_amount NUMERIC(18,2) NOT NULL,
    currency_id BIGINT NOT NULL,
    commission_status VARCHAR(20) NOT NULL,
    created_at TIMESTAMP NOT NULL,
    CHECK (commission_rate_percent BETWEEN 0 AND 100)
);

CREATE TABLE finance.chart_of_accounts (
    account_id BIGINT NOT NULL PRIMARY KEY,
    account_code VARCHAR(30) NOT NULL,
    account_name VARCHAR(150) NOT NULL,
    account_type VARCHAR(25) NOT NULL,
    account_subtype VARCHAR(40),
    parent_account_id BIGINT,
    normal_balance VARCHAR(10) NOT NULL,
    is_control_account BOOLEAN NOT NULL,
    is_active BOOLEAN NOT NULL,
    created_at TIMESTAMP NOT NULL,
    UNIQUE (account_code)
);

CREATE TABLE finance.cost_centres (
    cost_centre_id BIGINT NOT NULL PRIMARY KEY,
    cost_centre_code VARCHAR(30) NOT NULL,
    cost_centre_name VARCHAR(120) NOT NULL,
    legal_entity_id BIGINT NOT NULL,
    plant_id BIGINT,
    department_code VARCHAR(30),
    manager_employee_id BIGINT,
    is_active BOOLEAN NOT NULL,
    created_at TIMESTAMP NOT NULL,
    UNIQUE (cost_centre_code)
);

CREATE TABLE finance.fiscal_periods (
    fiscal_period_id BIGINT NOT NULL PRIMARY KEY,
    legal_entity_id BIGINT NOT NULL,
    fiscal_year INTEGER NOT NULL,
    period_number SMALLINT NOT NULL,
    period_name VARCHAR(30) NOT NULL,
    period_start_date DATE NOT NULL,
    period_end_date DATE NOT NULL,
    period_status VARCHAR(15) NOT NULL,
    created_at TIMESTAMP NOT NULL,
    UNIQUE (legal_entity_id,fiscal_year,period_number),
    CHECK (period_end_date>=period_start_date)
);

CREATE TABLE finance.journal_entries (
    journal_entry_id BIGINT NOT NULL PRIMARY KEY,
    journal_number VARCHAR(45) NOT NULL,
    legal_entity_id BIGINT NOT NULL,
    fiscal_period_id BIGINT NOT NULL,
    journal_date DATE NOT NULL,
    posting_date DATE,
    journal_source VARCHAR(30) NOT NULL,
    source_document_type VARCHAR(40),
    source_document_id BIGINT,
    journal_description TEXT,
    journal_status VARCHAR(20) NOT NULL,
    created_by_employee_id BIGINT,
    created_at TIMESTAMP NOT NULL,
    UNIQUE (journal_number)
);

CREATE TABLE finance.journal_lines (
    journal_line_id BIGINT NOT NULL PRIMARY KEY,
    journal_entry_id BIGINT NOT NULL,
    line_number INTEGER NOT NULL,
    account_id BIGINT NOT NULL,
    cost_centre_id BIGINT,
    debit_amount NUMERIC(20,2) NOT NULL,
    credit_amount NUMERIC(20,2) NOT NULL,
    currency_id BIGINT NOT NULL,
    exchange_rate NUMERIC(18,8) NOT NULL,
    functional_debit_amount NUMERIC(20,2) NOT NULL,
    functional_credit_amount NUMERIC(20,2) NOT NULL,
    line_description TEXT,
    UNIQUE (journal_entry_id,line_number),
    CHECK (exchange_rate>0),
    CHECK (debit_amount>=0 AND credit_amount>=0),
    CHECK (debit_amount=0 OR credit_amount=0)
);

CREATE TABLE finance.budgets (
    budget_id BIGINT NOT NULL PRIMARY KEY,
    budget_code VARCHAR(40) NOT NULL,
    legal_entity_id BIGINT NOT NULL,
    fiscal_year INTEGER NOT NULL,
    budget_version VARCHAR(20) NOT NULL,
    budget_status VARCHAR(20) NOT NULL,
    created_by_employee_id BIGINT,
    created_at TIMESTAMP NOT NULL,
    UNIQUE (budget_code)
);

CREATE TABLE finance.budget_lines (
    budget_line_id BIGINT NOT NULL PRIMARY KEY,
    budget_id BIGINT NOT NULL,
    fiscal_period_id BIGINT NOT NULL,
    account_id BIGINT NOT NULL,
    cost_centre_id BIGINT,
    budget_amount NUMERIC(20,2) NOT NULL,
    currency_id BIGINT NOT NULL,
    created_at TIMESTAMP NOT NULL
);

CREATE TABLE finance.customer_invoices (
    ar_invoice_id BIGINT NOT NULL PRIMARY KEY,
    sales_invoice_id BIGINT,
    customer_id BIGINT NOT NULL,
    legal_entity_id BIGINT NOT NULL,
    invoice_number VARCHAR(45) NOT NULL,
    invoice_date DATE NOT NULL,
    due_date DATE NOT NULL,
    currency_id BIGINT NOT NULL,
    exchange_rate NUMERIC(18,8) NOT NULL,
    invoice_amount NUMERIC(20,2) NOT NULL,
    open_amount NUMERIC(20,2) NOT NULL,
    ar_status VARCHAR(20) NOT NULL,
    created_at TIMESTAMP NOT NULL,
    UNIQUE (sales_invoice_id),
    CHECK (exchange_rate>0),
    CHECK (due_date>=invoice_date),
    CHECK (open_amount BETWEEN 0 AND invoice_amount)
);

CREATE TABLE finance.customer_receipts (
    ar_receipt_id BIGINT NOT NULL PRIMARY KEY,
    customer_payment_id BIGINT,
    customer_id BIGINT NOT NULL,
    legal_entity_id BIGINT NOT NULL,
    receipt_reference VARCHAR(60) NOT NULL,
    receipt_date DATE NOT NULL,
    currency_id BIGINT NOT NULL,
    exchange_rate NUMERIC(18,8) NOT NULL,
    receipt_amount NUMERIC(20,2) NOT NULL,
    receipt_status VARCHAR(20) NOT NULL,
    created_at TIMESTAMP NOT NULL,
    UNIQUE (customer_payment_id),
    CHECK (exchange_rate>0)
);

CREATE TABLE finance.receipt_allocations (
    receipt_allocation_id BIGINT NOT NULL PRIMARY KEY,
    ar_receipt_id BIGINT NOT NULL,
    ar_invoice_id BIGINT NOT NULL,
    allocated_amount NUMERIC(20,2) NOT NULL,
    allocation_date DATE NOT NULL,
    created_at TIMESTAMP NOT NULL
);

CREATE TABLE finance.supplier_bills (
    ap_bill_id BIGINT NOT NULL PRIMARY KEY,
    supplier_invoice_id BIGINT,
    supplier_id BIGINT NOT NULL,
    legal_entity_id BIGINT NOT NULL,
    bill_number VARCHAR(60) NOT NULL,
    bill_date DATE NOT NULL,
    due_date DATE NOT NULL,
    currency_id BIGINT NOT NULL,
    exchange_rate NUMERIC(18,8) NOT NULL,
    bill_amount NUMERIC(20,2) NOT NULL,
    open_amount NUMERIC(20,2) NOT NULL,
    ap_status VARCHAR(20) NOT NULL,
    created_at TIMESTAMP NOT NULL,
    UNIQUE (supplier_invoice_id),
    CHECK (exchange_rate>0),
    CHECK (open_amount BETWEEN 0 AND bill_amount)
);

CREATE TABLE finance.supplier_payments (
    supplier_payment_id BIGINT NOT NULL PRIMARY KEY,
    supplier_id BIGINT NOT NULL,
    legal_entity_id BIGINT NOT NULL,
    payment_reference VARCHAR(60) NOT NULL,
    payment_date DATE NOT NULL,
    currency_id BIGINT NOT NULL,
    exchange_rate NUMERIC(18,8) NOT NULL,
    payment_amount NUMERIC(20,2) NOT NULL,
    payment_status VARCHAR(20) NOT NULL,
    bank_reference VARCHAR(100),
    created_at TIMESTAMP NOT NULL,
    CHECK (exchange_rate>0)
);

CREATE TABLE finance.supplier_payment_allocations (
    supplier_payment_allocation_id BIGINT NOT NULL PRIMARY KEY,
    supplier_payment_id BIGINT NOT NULL,
    ap_bill_id BIGINT NOT NULL,
    allocated_amount NUMERIC(20,2) NOT NULL,
    allocation_date DATE NOT NULL,
    created_at TIMESTAMP NOT NULL
);

CREATE TABLE finance.expenses (
    expense_id BIGINT NOT NULL PRIMARY KEY,
    expense_reference VARCHAR(45) NOT NULL,
    legal_entity_id BIGINT NOT NULL,
    cost_centre_id BIGINT,
    account_id BIGINT NOT NULL,
    employee_id BIGINT,
    expense_date DATE NOT NULL,
    posting_date DATE,
    expense_category VARCHAR(35) NOT NULL,
    description TEXT,
    currency_id BIGINT NOT NULL,
    exchange_rate NUMERIC(18,8) NOT NULL,
    expense_amount NUMERIC(20,2) NOT NULL,
    expense_status VARCHAR(20) NOT NULL,
    created_at TIMESTAMP NOT NULL,
    UNIQUE (expense_reference),
    CHECK (exchange_rate>0)
);

CREATE TABLE finance.fixed_assets (
    fixed_asset_id BIGINT NOT NULL PRIMARY KEY,
    asset_number VARCHAR(45) NOT NULL,
    asset_name VARCHAR(150) NOT NULL,
    legal_entity_id BIGINT NOT NULL,
    plant_id BIGINT,
    asset_account_id BIGINT NOT NULL,
    accumulated_depreciation_account_id BIGINT NOT NULL,
    depreciation_expense_account_id BIGINT NOT NULL,
    acquisition_date DATE NOT NULL,
    capitalisation_date DATE,
    acquisition_cost NUMERIC(20,2) NOT NULL,
    residual_value NUMERIC(20,2) NOT NULL,
    useful_life_months INTEGER NOT NULL,
    depreciation_method VARCHAR(25) NOT NULL,
    asset_status VARCHAR(20) NOT NULL,
    created_at TIMESTAMP NOT NULL,
    UNIQUE (asset_number)
);

CREATE TABLE finance.asset_depreciation (
    asset_depreciation_id BIGINT NOT NULL PRIMARY KEY,
    fixed_asset_id BIGINT NOT NULL,
    fiscal_period_id BIGINT NOT NULL,
    depreciation_date DATE NOT NULL,
    depreciation_amount NUMERIC(20,2) NOT NULL,
    accumulated_depreciation NUMERIC(20,2) NOT NULL,
    journal_entry_id BIGINT,
    created_at TIMESTAMP NOT NULL,
    UNIQUE (fixed_asset_id,depreciation_date)
);

CREATE TABLE finance.tax_transactions (
    tax_transaction_id BIGINT NOT NULL PRIMARY KEY,
    legal_entity_id BIGINT NOT NULL,
    fiscal_period_id BIGINT NOT NULL,
    transaction_date DATE NOT NULL,
    source_document_type VARCHAR(40) NOT NULL,
    source_document_id BIGINT NOT NULL,
    tax_type VARCHAR(30) NOT NULL,
    tax_code VARCHAR(30) NOT NULL,
    taxable_amount NUMERIC(20,2) NOT NULL,
    tax_rate_percent NUMERIC(8,4) NOT NULL,
    tax_amount NUMERIC(20,2) NOT NULL,
    currency_id BIGINT NOT NULL,
    created_at TIMESTAMP NOT NULL,
    CHECK (tax_rate_percent BETWEEN 0 AND 100)
);

CREATE TABLE finance.bank_accounts (
    bank_account_id BIGINT NOT NULL PRIMARY KEY,
    legal_entity_id BIGINT NOT NULL,
    bank_name VARCHAR(120) NOT NULL,
    account_name VARCHAR(120) NOT NULL,
    account_reference_masked VARCHAR(40) NOT NULL,
    currency_id BIGINT NOT NULL,
    country_id BIGINT NOT NULL,
    account_type VARCHAR(25) NOT NULL,
    is_active BOOLEAN NOT NULL,
    created_at TIMESTAMP NOT NULL
);

CREATE TABLE finance.bank_transactions (
    bank_transaction_id BIGINT NOT NULL PRIMARY KEY,
    bank_account_id BIGINT NOT NULL,
    statement_reference VARCHAR(60) NOT NULL,
    transaction_date DATE NOT NULL,
    value_date DATE,
    transaction_type VARCHAR(20) NOT NULL,
    description TEXT,
    debit_amount NUMERIC(20,2) NOT NULL,
    credit_amount NUMERIC(20,2) NOT NULL,
    currency_id BIGINT NOT NULL,
    matched_status VARCHAR(20) NOT NULL,
    created_at TIMESTAMP NOT NULL
);

CREATE TABLE finance.bank_reconciliations (
    bank_reconciliation_id BIGINT NOT NULL PRIMARY KEY,
    bank_transaction_id BIGINT NOT NULL,
    journal_entry_id BIGINT,
    ar_receipt_id BIGINT,
    supplier_payment_id BIGINT,
    matched_amount NUMERIC(20,2) NOT NULL,
    reconciliation_date DATE NOT NULL,
    reconciliation_status VARCHAR(20) NOT NULL,
    match_method VARCHAR(20) NOT NULL,
    created_at TIMESTAMP NOT NULL,
    UNIQUE (bank_transaction_id)
);

ALTER TABLE master_data.units_of_measure ADD FOREIGN KEY (base_uom_id) REFERENCES master_data.units_of_measure (uom_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE master_data.locations ADD FOREIGN KEY (country_id) REFERENCES master_data.countries (country_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE master_data.exchange_rates ADD FOREIGN KEY (from_currency_id) REFERENCES master_data.currencies (currency_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE master_data.exchange_rates ADD FOREIGN KEY (to_currency_id) REFERENCES master_data.currencies (currency_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE organization.legal_entities ADD FOREIGN KEY (country_id) REFERENCES master_data.countries (country_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE organization.legal_entities ADD FOREIGN KEY (functional_currency_id) REFERENCES master_data.currencies (currency_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE organization.plants ADD FOREIGN KEY (legal_entity_id) REFERENCES organization.legal_entities (legal_entity_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE organization.plants ADD FOREIGN KEY (location_id) REFERENCES master_data.locations (location_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE organization.plants ADD FOREIGN KEY (capacity_uom_id) REFERENCES master_data.units_of_measure (uom_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE organization.departments ADD FOREIGN KEY (legal_entity_id) REFERENCES organization.legal_entities (legal_entity_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE organization.departments ADD FOREIGN KEY (parent_department_id) REFERENCES organization.departments (department_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE organization.employees ADD FOREIGN KEY (legal_entity_id) REFERENCES organization.legal_entities (legal_entity_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE organization.employees ADD FOREIGN KEY (department_id) REFERENCES organization.departments (department_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE organization.employees ADD FOREIGN KEY (plant_id) REFERENCES organization.plants (plant_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE organization.employees ADD FOREIGN KEY (work_location_id) REFERENCES master_data.locations (location_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE organization.employees ADD FOREIGN KEY (manager_employee_id) REFERENCES organization.employees (employee_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE organization.employee_shift_assignments ADD FOREIGN KEY (employee_id) REFERENCES organization.employees (employee_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE organization.employee_shift_assignments ADD FOREIGN KEY (shift_id) REFERENCES organization.shifts (shift_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE organization.employee_shift_assignments ADD FOREIGN KEY (plant_id) REFERENCES organization.plants (plant_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE organization.employee_attendance ADD FOREIGN KEY (employee_id) REFERENCES organization.employees (employee_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE organization.employee_attendance ADD FOREIGN KEY (shift_id) REFERENCES organization.shifts (shift_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE organization.employee_attendance ADD FOREIGN KEY (plant_id) REFERENCES organization.plants (plant_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE product.product_categories ADD FOREIGN KEY (parent_category_id) REFERENCES product.product_categories (category_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE product.product_families ADD FOREIGN KEY (category_id) REFERENCES product.product_categories (category_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE product.products ADD FOREIGN KEY (category_id) REFERENCES product.product_categories (category_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE product.products ADD FOREIGN KEY (family_id) REFERENCES product.product_families (family_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE product.products ADD FOREIGN KEY (base_uom_id) REFERENCES master_data.units_of_measure (uom_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE product.product_revisions ADD FOREIGN KEY (product_id) REFERENCES product.products (product_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE product.product_revisions ADD FOREIGN KEY (approved_by_employee_id) REFERENCES organization.employees (employee_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE product.product_attributes ADD FOREIGN KEY (uom_id) REFERENCES master_data.units_of_measure (uom_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE product.product_attribute_values ADD FOREIGN KEY (product_id) REFERENCES product.products (product_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE product.product_attribute_values ADD FOREIGN KEY (product_revision_id) REFERENCES product.product_revisions (product_revision_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE product.product_attribute_values ADD FOREIGN KEY (attribute_id) REFERENCES product.product_attributes (attribute_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE product.bills_of_materials ADD FOREIGN KEY (parent_product_id) REFERENCES product.products (product_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE product.bills_of_materials ADD FOREIGN KEY (parent_product_revision_id) REFERENCES product.product_revisions (product_revision_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE product.bills_of_materials ADD FOREIGN KEY (output_uom_id) REFERENCES master_data.units_of_measure (uom_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE product.bom_components ADD FOREIGN KEY (bom_id) REFERENCES product.bills_of_materials (bom_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE product.bom_components ADD FOREIGN KEY (component_product_id) REFERENCES product.products (product_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE product.bom_components ADD FOREIGN KEY (component_product_revision_id) REFERENCES product.product_revisions (product_revision_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE product.bom_components ADD FOREIGN KEY (component_uom_id) REFERENCES master_data.units_of_measure (uom_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE product.product_plant_settings ADD FOREIGN KEY (product_id) REFERENCES product.products (product_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE product.product_plant_settings ADD FOREIGN KEY (plant_id) REFERENCES organization.plants (plant_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE product.product_plant_settings ADD FOREIGN KEY (preferred_supplier_id) REFERENCES supplier.suppliers (supplier_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE supplier.supplier_categories ADD FOREIGN KEY (parent_category_id) REFERENCES supplier.supplier_categories (supplier_category_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE supplier.suppliers ADD FOREIGN KEY (supplier_category_id) REFERENCES supplier.supplier_categories (supplier_category_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE supplier.suppliers ADD FOREIGN KEY (country_id) REFERENCES master_data.countries (country_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE supplier.suppliers ADD FOREIGN KEY (approved_by_employee_id) REFERENCES organization.employees (employee_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE supplier.supplier_sites ADD FOREIGN KEY (supplier_id) REFERENCES supplier.suppliers (supplier_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE supplier.supplier_sites ADD FOREIGN KEY (location_id) REFERENCES master_data.locations (location_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE supplier.supplier_sites ADD FOREIGN KEY (country_id) REFERENCES master_data.countries (country_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE supplier.supplier_contacts ADD FOREIGN KEY (supplier_id) REFERENCES supplier.suppliers (supplier_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE supplier.supplier_contacts ADD FOREIGN KEY (supplier_site_id) REFERENCES supplier.supplier_sites (supplier_site_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE supplier.supplier_certifications ADD FOREIGN KEY (supplier_id) REFERENCES supplier.suppliers (supplier_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE supplier.supplier_certifications ADD FOREIGN KEY (verified_by_employee_id) REFERENCES organization.employees (employee_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE supplier.supplier_products ADD FOREIGN KEY (supplier_id) REFERENCES supplier.suppliers (supplier_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE supplier.supplier_products ADD FOREIGN KEY (product_id) REFERENCES product.products (product_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE supplier.supplier_products ADD FOREIGN KEY (purchase_uom_id) REFERENCES master_data.units_of_measure (uom_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE supplier.supplier_products ADD FOREIGN KEY (price_currency_id) REFERENCES master_data.currencies (currency_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE supplier.supplier_performance_reviews ADD FOREIGN KEY (supplier_id) REFERENCES supplier.suppliers (supplier_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE supplier.supplier_performance_reviews ADD FOREIGN KEY (plant_id) REFERENCES organization.plants (plant_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE supplier.supplier_performance_reviews ADD FOREIGN KEY (reviewed_by_employee_id) REFERENCES organization.employees (employee_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE supplier.supplier_risk_assessments ADD FOREIGN KEY (supplier_id) REFERENCES supplier.suppliers (supplier_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE supplier.supplier_risk_assessments ADD FOREIGN KEY (assessed_by_employee_id) REFERENCES organization.employees (employee_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE procurement.purchase_requisitions ADD FOREIGN KEY (legal_entity_id) REFERENCES organization.legal_entities (legal_entity_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE procurement.purchase_requisitions ADD FOREIGN KEY (plant_id) REFERENCES organization.plants (plant_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE procurement.purchase_requisitions ADD FOREIGN KEY (requested_by_employee_id) REFERENCES organization.employees (employee_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE procurement.purchase_requisitions ADD FOREIGN KEY (approved_by_employee_id) REFERENCES organization.employees (employee_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE procurement.purchase_requisition_lines ADD FOREIGN KEY (requisition_id) REFERENCES procurement.purchase_requisitions (requisition_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE procurement.purchase_requisition_lines ADD FOREIGN KEY (product_id) REFERENCES product.products (product_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE procurement.purchase_requisition_lines ADD FOREIGN KEY (requested_uom_id) REFERENCES master_data.units_of_measure (uom_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE procurement.purchase_requisition_lines ADD FOREIGN KEY (estimated_currency_id) REFERENCES master_data.currencies (currency_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE procurement.purchase_requisition_lines ADD FOREIGN KEY (preferred_supplier_id) REFERENCES supplier.suppliers (supplier_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE procurement.purchase_orders ADD FOREIGN KEY (legal_entity_id) REFERENCES organization.legal_entities (legal_entity_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE procurement.purchase_orders ADD FOREIGN KEY (plant_id) REFERENCES organization.plants (plant_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE procurement.purchase_orders ADD FOREIGN KEY (supplier_id) REFERENCES supplier.suppliers (supplier_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE procurement.purchase_orders ADD FOREIGN KEY (supplier_site_id) REFERENCES supplier.supplier_sites (supplier_site_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE procurement.purchase_orders ADD FOREIGN KEY (order_currency_id) REFERENCES master_data.currencies (currency_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE procurement.purchase_orders ADD FOREIGN KEY (buyer_employee_id) REFERENCES organization.employees (employee_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE procurement.purchase_orders ADD FOREIGN KEY (approved_by_employee_id) REFERENCES organization.employees (employee_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE procurement.purchase_orders ADD FOREIGN KEY (source_requisition_id) REFERENCES procurement.purchase_requisitions (requisition_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE procurement.purchase_order_lines ADD FOREIGN KEY (purchase_order_id) REFERENCES procurement.purchase_orders (purchase_order_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE procurement.purchase_order_lines ADD FOREIGN KEY (product_id) REFERENCES product.products (product_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE procurement.purchase_order_lines ADD FOREIGN KEY (supplier_product_id) REFERENCES supplier.supplier_products (supplier_product_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE procurement.purchase_order_lines ADD FOREIGN KEY (order_uom_id) REFERENCES master_data.units_of_measure (uom_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE procurement.goods_receipts ADD FOREIGN KEY (purchase_order_id) REFERENCES procurement.purchase_orders (purchase_order_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE procurement.goods_receipts ADD FOREIGN KEY (plant_id) REFERENCES organization.plants (plant_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE procurement.goods_receipts ADD FOREIGN KEY (received_by_employee_id) REFERENCES organization.employees (employee_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE procurement.goods_receipt_lines ADD FOREIGN KEY (goods_receipt_id) REFERENCES procurement.goods_receipts (goods_receipt_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE procurement.goods_receipt_lines ADD FOREIGN KEY (po_line_id) REFERENCES procurement.purchase_order_lines (po_line_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE procurement.goods_receipt_lines ADD FOREIGN KEY (receipt_uom_id) REFERENCES master_data.units_of_measure (uom_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE procurement.supplier_invoices ADD FOREIGN KEY (supplier_id) REFERENCES supplier.suppliers (supplier_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE procurement.supplier_invoices ADD FOREIGN KEY (purchase_order_id) REFERENCES procurement.purchase_orders (purchase_order_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE procurement.supplier_invoices ADD FOREIGN KEY (invoice_currency_id) REFERENCES master_data.currencies (currency_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE procurement.supplier_invoices ADD FOREIGN KEY (matched_by_employee_id) REFERENCES organization.employees (employee_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE procurement.supplier_invoice_lines ADD FOREIGN KEY (supplier_invoice_id) REFERENCES procurement.supplier_invoices (supplier_invoice_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE procurement.supplier_invoice_lines ADD FOREIGN KEY (po_line_id) REFERENCES procurement.purchase_order_lines (po_line_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE procurement.supplier_invoice_lines ADD FOREIGN KEY (product_id) REFERENCES product.products (product_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE procurement.supplier_invoice_lines ADD FOREIGN KEY (invoice_uom_id) REFERENCES master_data.units_of_measure (uom_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE procurement.purchase_returns ADD FOREIGN KEY (supplier_id) REFERENCES supplier.suppliers (supplier_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE procurement.purchase_returns ADD FOREIGN KEY (purchase_order_id) REFERENCES procurement.purchase_orders (purchase_order_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE procurement.purchase_returns ADD FOREIGN KEY (goods_receipt_id) REFERENCES procurement.goods_receipts (goods_receipt_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE procurement.purchase_returns ADD FOREIGN KEY (initiated_by_employee_id) REFERENCES organization.employees (employee_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE procurement.purchase_returns ADD FOREIGN KEY (approved_by_employee_id) REFERENCES organization.employees (employee_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE procurement.purchase_return_lines ADD FOREIGN KEY (purchase_return_id) REFERENCES procurement.purchase_returns (purchase_return_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE procurement.purchase_return_lines ADD FOREIGN KEY (goods_receipt_line_id) REFERENCES procurement.goods_receipt_lines (goods_receipt_line_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE procurement.purchase_return_lines ADD FOREIGN KEY (po_line_id) REFERENCES procurement.purchase_order_lines (po_line_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE procurement.purchase_return_lines ADD FOREIGN KEY (product_id) REFERENCES product.products (product_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE procurement.purchase_return_lines ADD FOREIGN KEY (return_uom_id) REFERENCES master_data.units_of_measure (uom_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE inventory.warehouses ADD FOREIGN KEY (plant_id) REFERENCES organization.plants (plant_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE inventory.warehouses ADD FOREIGN KEY (location_id) REFERENCES master_data.locations (location_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE inventory.storage_locations ADD FOREIGN KEY (warehouse_id) REFERENCES inventory.warehouses (warehouse_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE inventory.storage_locations ADD FOREIGN KEY (capacity_uom_id) REFERENCES master_data.units_of_measure (uom_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE inventory.inventory_lots ADD FOREIGN KEY (product_id) REFERENCES product.products (product_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE inventory.inventory_lots ADD FOREIGN KEY (supplier_id) REFERENCES supplier.suppliers (supplier_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE inventory.inventory_balances ADD FOREIGN KEY (product_id) REFERENCES product.products (product_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE inventory.inventory_balances ADD FOREIGN KEY (warehouse_id) REFERENCES inventory.warehouses (warehouse_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE inventory.inventory_balances ADD FOREIGN KEY (storage_location_id) REFERENCES inventory.storage_locations (storage_location_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE inventory.inventory_balances ADD FOREIGN KEY (inventory_lot_id) REFERENCES inventory.inventory_lots (inventory_lot_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE inventory.inventory_balances ADD FOREIGN KEY (inventory_uom_id) REFERENCES master_data.units_of_measure (uom_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE inventory.inventory_transactions ADD FOREIGN KEY (product_id) REFERENCES product.products (product_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE inventory.inventory_transactions ADD FOREIGN KEY (warehouse_id) REFERENCES inventory.warehouses (warehouse_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE inventory.inventory_transactions ADD FOREIGN KEY (storage_location_id) REFERENCES inventory.storage_locations (storage_location_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE inventory.inventory_transactions ADD FOREIGN KEY (inventory_lot_id) REFERENCES inventory.inventory_lots (inventory_lot_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE inventory.inventory_transactions ADD FOREIGN KEY (transaction_uom_id) REFERENCES master_data.units_of_measure (uom_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE inventory.inventory_transactions ADD FOREIGN KEY (cost_currency_id) REFERENCES master_data.currencies (currency_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE inventory.inventory_transactions ADD FOREIGN KEY (performed_by_employee_id) REFERENCES organization.employees (employee_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE inventory.stock_transfers ADD FOREIGN KEY (from_warehouse_id) REFERENCES inventory.warehouses (warehouse_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE inventory.stock_transfers ADD FOREIGN KEY (to_warehouse_id) REFERENCES inventory.warehouses (warehouse_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE inventory.stock_transfers ADD FOREIGN KEY (requested_by_employee_id) REFERENCES organization.employees (employee_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE inventory.stock_transfers ADD FOREIGN KEY (approved_by_employee_id) REFERENCES organization.employees (employee_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE inventory.stock_transfer_lines ADD FOREIGN KEY (stock_transfer_id) REFERENCES inventory.stock_transfers (stock_transfer_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE inventory.stock_transfer_lines ADD FOREIGN KEY (product_id) REFERENCES product.products (product_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE inventory.stock_transfer_lines ADD FOREIGN KEY (inventory_lot_id) REFERENCES inventory.inventory_lots (inventory_lot_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE inventory.stock_transfer_lines ADD FOREIGN KEY (from_storage_location_id) REFERENCES inventory.storage_locations (storage_location_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE inventory.stock_transfer_lines ADD FOREIGN KEY (to_storage_location_id) REFERENCES inventory.storage_locations (storage_location_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE inventory.stock_transfer_lines ADD FOREIGN KEY (transfer_uom_id) REFERENCES master_data.units_of_measure (uom_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE inventory.stock_adjustments ADD FOREIGN KEY (warehouse_id) REFERENCES inventory.warehouses (warehouse_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE inventory.stock_adjustments ADD FOREIGN KEY (product_id) REFERENCES product.products (product_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE inventory.stock_adjustments ADD FOREIGN KEY (storage_location_id) REFERENCES inventory.storage_locations (storage_location_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE inventory.stock_adjustments ADD FOREIGN KEY (inventory_lot_id) REFERENCES inventory.inventory_lots (inventory_lot_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE inventory.stock_adjustments ADD FOREIGN KEY (counted_by_employee_id) REFERENCES organization.employees (employee_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE inventory.stock_adjustments ADD FOREIGN KEY (approved_by_employee_id) REFERENCES organization.employees (employee_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE inventory.inventory_reservations ADD FOREIGN KEY (product_id) REFERENCES product.products (product_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE inventory.inventory_reservations ADD FOREIGN KEY (warehouse_id) REFERENCES inventory.warehouses (warehouse_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE inventory.inventory_reservations ADD FOREIGN KEY (storage_location_id) REFERENCES inventory.storage_locations (storage_location_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE inventory.inventory_reservations ADD FOREIGN KEY (inventory_lot_id) REFERENCES inventory.inventory_lots (inventory_lot_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE inventory.inventory_reservations ADD FOREIGN KEY (reservation_uom_id) REFERENCES master_data.units_of_measure (uom_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE inventory.inventory_reservations ADD FOREIGN KEY (created_by_employee_id) REFERENCES organization.employees (employee_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE inventory.cycle_count_headers ADD FOREIGN KEY (warehouse_id) REFERENCES inventory.warehouses (warehouse_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE inventory.cycle_count_headers ADD FOREIGN KEY (assigned_to_employee_id) REFERENCES organization.employees (employee_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE inventory.cycle_count_headers ADD FOREIGN KEY (approved_by_employee_id) REFERENCES organization.employees (employee_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE inventory.cycle_count_lines ADD FOREIGN KEY (cycle_count_id) REFERENCES inventory.cycle_count_headers (cycle_count_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE inventory.cycle_count_lines ADD FOREIGN KEY (product_id) REFERENCES product.products (product_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE inventory.cycle_count_lines ADD FOREIGN KEY (storage_location_id) REFERENCES inventory.storage_locations (storage_location_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE inventory.cycle_count_lines ADD FOREIGN KEY (inventory_lot_id) REFERENCES inventory.inventory_lots (inventory_lot_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE inventory.cycle_count_lines ADD FOREIGN KEY (counted_by_employee_id) REFERENCES organization.employees (employee_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE manufacturing.work_centres ADD FOREIGN KEY (plant_id) REFERENCES organization.plants (plant_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE manufacturing.work_centres ADD FOREIGN KEY (capacity_uom_id) REFERENCES master_data.units_of_measure (uom_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE manufacturing.machines ADD FOREIGN KEY (work_centre_id) REFERENCES manufacturing.work_centres (work_centre_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE manufacturing.machines ADD FOREIGN KEY (capacity_uom_id) REFERENCES master_data.units_of_measure (uom_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE manufacturing.production_routings ADD FOREIGN KEY (product_id) REFERENCES product.products (product_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE manufacturing.production_routings ADD FOREIGN KEY (revision_id) REFERENCES product.product_revisions (product_revision_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE manufacturing.production_routings ADD FOREIGN KEY (plant_id) REFERENCES organization.plants (plant_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE manufacturing.routing_operations ADD FOREIGN KEY (routing_id) REFERENCES manufacturing.production_routings (routing_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE manufacturing.routing_operations ADD FOREIGN KEY (work_centre_id) REFERENCES manufacturing.work_centres (work_centre_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE manufacturing.production_orders ADD FOREIGN KEY (product_id) REFERENCES product.products (product_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE manufacturing.production_orders ADD FOREIGN KEY (revision_id) REFERENCES product.product_revisions (product_revision_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE manufacturing.production_orders ADD FOREIGN KEY (plant_id) REFERENCES organization.plants (plant_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE manufacturing.production_orders ADD FOREIGN KEY (routing_id) REFERENCES manufacturing.production_routings (routing_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE manufacturing.production_orders ADD FOREIGN KEY (output_warehouse_id) REFERENCES inventory.warehouses (warehouse_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE manufacturing.production_orders ADD FOREIGN KEY (created_by_employee_id) REFERENCES organization.employees (employee_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE manufacturing.production_order_operations ADD FOREIGN KEY (production_order_id) REFERENCES manufacturing.production_orders (production_order_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE manufacturing.production_order_operations ADD FOREIGN KEY (routing_operation_id) REFERENCES manufacturing.routing_operations (routing_operation_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE manufacturing.production_order_operations ADD FOREIGN KEY (work_centre_id) REFERENCES manufacturing.work_centres (work_centre_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE manufacturing.production_order_operations ADD FOREIGN KEY (machine_id) REFERENCES manufacturing.machines (machine_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE manufacturing.production_order_operations ADD FOREIGN KEY (assigned_employee_id) REFERENCES organization.employees (employee_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE manufacturing.material_consumption ADD FOREIGN KEY (production_order_id) REFERENCES manufacturing.production_orders (production_order_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE manufacturing.material_consumption ADD FOREIGN KEY (production_order_operation_id) REFERENCES manufacturing.production_order_operations (production_order_operation_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE manufacturing.material_consumption ADD FOREIGN KEY (component_product_id) REFERENCES product.products (product_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE manufacturing.material_consumption ADD FOREIGN KEY (warehouse_id) REFERENCES inventory.warehouses (warehouse_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE manufacturing.material_consumption ADD FOREIGN KEY (lot_id) REFERENCES inventory.inventory_lots (inventory_lot_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE manufacturing.material_consumption ADD FOREIGN KEY (inventory_transaction_id) REFERENCES inventory.inventory_transactions (inventory_transaction_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE manufacturing.material_consumption ADD FOREIGN KEY (uom_id) REFERENCES master_data.units_of_measure (uom_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE manufacturing.material_consumption ADD FOREIGN KEY (currency_id) REFERENCES master_data.currencies (currency_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE manufacturing.production_outputs ADD FOREIGN KEY (production_order_id) REFERENCES manufacturing.production_orders (production_order_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE manufacturing.production_outputs ADD FOREIGN KEY (production_order_operation_id) REFERENCES manufacturing.production_order_operations (production_order_operation_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE manufacturing.production_outputs ADD FOREIGN KEY (product_id) REFERENCES product.products (product_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE manufacturing.production_outputs ADD FOREIGN KEY (warehouse_id) REFERENCES inventory.warehouses (warehouse_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE manufacturing.production_outputs ADD FOREIGN KEY (lot_id) REFERENCES inventory.inventory_lots (inventory_lot_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE manufacturing.production_outputs ADD FOREIGN KEY (inventory_transaction_id) REFERENCES inventory.inventory_transactions (inventory_transaction_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE manufacturing.production_outputs ADD FOREIGN KEY (uom_id) REFERENCES master_data.units_of_measure (uom_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE manufacturing.downtime_events ADD FOREIGN KEY (machine_id) REFERENCES manufacturing.machines (machine_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE manufacturing.downtime_events ADD FOREIGN KEY (work_centre_id) REFERENCES manufacturing.work_centres (work_centre_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE manufacturing.downtime_events ADD FOREIGN KEY (production_order_id) REFERENCES manufacturing.production_orders (production_order_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE manufacturing.downtime_events ADD FOREIGN KEY (production_order_operation_id) REFERENCES manufacturing.production_order_operations (production_order_operation_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE manufacturing.downtime_events ADD FOREIGN KEY (reported_by_employee_id) REFERENCES organization.employees (employee_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE manufacturing.quality_inspections ADD FOREIGN KEY (production_order_id) REFERENCES manufacturing.production_orders (production_order_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE manufacturing.quality_inspections ADD FOREIGN KEY (production_order_operation_id) REFERENCES manufacturing.production_order_operations (production_order_operation_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE manufacturing.quality_inspections ADD FOREIGN KEY (product_id) REFERENCES product.products (product_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE manufacturing.quality_inspections ADD FOREIGN KEY (lot_id) REFERENCES inventory.inventory_lots (inventory_lot_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE manufacturing.quality_inspections ADD FOREIGN KEY (inspector_employee_id) REFERENCES organization.employees (employee_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE manufacturing.scrap_rework ADD FOREIGN KEY (production_order_id) REFERENCES manufacturing.production_orders (production_order_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE manufacturing.scrap_rework ADD FOREIGN KEY (production_order_operation_id) REFERENCES manufacturing.production_order_operations (production_order_operation_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE manufacturing.scrap_rework ADD FOREIGN KEY (product_id) REFERENCES product.products (product_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE manufacturing.scrap_rework ADD FOREIGN KEY (lot_id) REFERENCES inventory.inventory_lots (inventory_lot_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE manufacturing.scrap_rework ADD FOREIGN KEY (uom_id) REFERENCES master_data.units_of_measure (uom_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE manufacturing.scrap_rework ADD FOREIGN KEY (currency_id) REFERENCES master_data.currencies (currency_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE manufacturing.scrap_rework ADD FOREIGN KEY (approved_by_employee_id) REFERENCES organization.employees (employee_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE quality.inspection_plans ADD FOREIGN KEY (product_id) REFERENCES product.products (product_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE quality.inspection_plans ADD FOREIGN KEY (product_category_id) REFERENCES product.product_categories (category_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE quality.inspection_plans ADD FOREIGN KEY (supplier_id) REFERENCES supplier.suppliers (supplier_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE quality.inspection_plans ADD FOREIGN KEY (plant_id) REFERENCES organization.plants (plant_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE quality.inspection_characteristics ADD FOREIGN KEY (inspection_plan_id) REFERENCES quality.inspection_plans (inspection_plan_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE quality.inspection_characteristics ADD FOREIGN KEY (uom_id) REFERENCES master_data.units_of_measure (uom_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE quality.inspection_lots ADD FOREIGN KEY (inspection_plan_id) REFERENCES quality.inspection_plans (inspection_plan_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE quality.inspection_lots ADD FOREIGN KEY (product_id) REFERENCES product.products (product_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE quality.inspection_lots ADD FOREIGN KEY (supplier_id) REFERENCES supplier.suppliers (supplier_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE quality.inspection_lots ADD FOREIGN KEY (plant_id) REFERENCES organization.plants (plant_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE quality.inspection_lots ADD FOREIGN KEY (lot_id) REFERENCES inventory.inventory_lots (inventory_lot_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE quality.inspection_lots ADD FOREIGN KEY (uom_id) REFERENCES master_data.units_of_measure (uom_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE quality.inspection_results ADD FOREIGN KEY (inspection_lot_id) REFERENCES quality.inspection_lots (inspection_lot_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE quality.inspection_results ADD FOREIGN KEY (inspection_characteristic_id) REFERENCES quality.inspection_characteristics (inspection_characteristic_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE quality.inspection_results ADD FOREIGN KEY (inspected_by_employee_id) REFERENCES organization.employees (employee_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE quality.quality_nonconformances ADD FOREIGN KEY (inspection_lot_id) REFERENCES quality.inspection_lots (inspection_lot_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE quality.quality_nonconformances ADD FOREIGN KEY (inspection_result_id) REFERENCES quality.inspection_results (inspection_result_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE quality.quality_nonconformances ADD FOREIGN KEY (production_order_id) REFERENCES manufacturing.production_orders (production_order_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE quality.quality_nonconformances ADD FOREIGN KEY (product_id) REFERENCES product.products (product_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE quality.quality_nonconformances ADD FOREIGN KEY (supplier_id) REFERENCES supplier.suppliers (supplier_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE quality.quality_nonconformances ADD FOREIGN KEY (plant_id) REFERENCES organization.plants (plant_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE quality.quality_nonconformances ADD FOREIGN KEY (lot_id) REFERENCES inventory.inventory_lots (inventory_lot_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE quality.quality_nonconformances ADD FOREIGN KEY (uom_id) REFERENCES master_data.units_of_measure (uom_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE quality.quality_dispositions ADD FOREIGN KEY (nonconformance_id) REFERENCES quality.quality_nonconformances (nonconformance_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE quality.quality_dispositions ADD FOREIGN KEY (uom_id) REFERENCES master_data.units_of_measure (uom_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE quality.quality_dispositions ADD FOREIGN KEY (approved_by_employee_id) REFERENCES organization.employees (employee_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE quality.quality_dispositions ADD FOREIGN KEY (currency_id) REFERENCES master_data.currencies (currency_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE quality.corrective_actions ADD FOREIGN KEY (nonconformance_id) REFERENCES quality.quality_nonconformances (nonconformance_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE quality.corrective_actions ADD FOREIGN KEY (action_owner_employee_id) REFERENCES organization.employees (employee_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE quality.customer_complaints ADD FOREIGN KEY (customer_id) REFERENCES sales.customers (customer_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE quality.customer_complaints ADD FOREIGN KEY (dealer_id) REFERENCES sales.dealers (dealer_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE quality.customer_complaints ADD FOREIGN KEY (product_id) REFERENCES product.products (product_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE quality.customer_complaints ADD FOREIGN KEY (lot_id) REFERENCES inventory.inventory_lots (inventory_lot_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE quality.customer_complaints ADD FOREIGN KEY (sales_order_id) REFERENCES sales.sales_orders (sales_order_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE quality.complaint_resolutions ADD FOREIGN KEY (customer_complaint_id) REFERENCES quality.customer_complaints (customer_complaint_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE quality.complaint_resolutions ADD FOREIGN KEY (currency_id) REFERENCES master_data.currencies (currency_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE quality.complaint_resolutions ADD FOREIGN KEY (responsible_employee_id) REFERENCES organization.employees (employee_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE quality.quality_audits ADD FOREIGN KEY (plant_id) REFERENCES organization.plants (plant_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE quality.quality_audits ADD FOREIGN KEY (supplier_id) REFERENCES supplier.suppliers (supplier_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE quality.quality_audits ADD FOREIGN KEY (audit_lead_employee_id) REFERENCES organization.employees (employee_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE quality.quality_audit_findings ADD FOREIGN KEY (quality_audit_id) REFERENCES quality.quality_audits (quality_audit_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE quality.quality_audit_findings ADD FOREIGN KEY (corrective_action_id) REFERENCES quality.corrective_actions (corrective_action_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.customers ADD FOREIGN KEY (country_id) REFERENCES master_data.countries (country_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.customers ADD FOREIGN KEY (default_currency_id) REFERENCES master_data.currencies (currency_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.customer_sites ADD FOREIGN KEY (customer_id) REFERENCES sales.customers (customer_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.customer_sites ADD FOREIGN KEY (country_id) REFERENCES master_data.countries (country_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.customer_contacts ADD FOREIGN KEY (customer_id) REFERENCES sales.customers (customer_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.customer_contacts ADD FOREIGN KEY (customer_site_id) REFERENCES sales.customer_sites (customer_site_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.dealers ADD FOREIGN KEY (parent_dealer_id) REFERENCES sales.dealers (dealer_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.dealers ADD FOREIGN KEY (customer_id) REFERENCES sales.customers (customer_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.dealers ADD FOREIGN KEY (country_id) REFERENCES master_data.countries (country_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.sales_representatives ADD FOREIGN KEY (employee_id) REFERENCES organization.employees (employee_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.sales_representatives ADD FOREIGN KEY (manager_representative_id) REFERENCES sales.sales_representatives (sales_representative_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.sales_quotations ADD FOREIGN KEY (customer_id) REFERENCES sales.customers (customer_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.sales_quotations ADD FOREIGN KEY (customer_site_id) REFERENCES sales.customer_sites (customer_site_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.sales_quotations ADD FOREIGN KEY (dealer_id) REFERENCES sales.dealers (dealer_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.sales_quotations ADD FOREIGN KEY (sales_representative_id) REFERENCES sales.sales_representatives (sales_representative_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.sales_quotations ADD FOREIGN KEY (legal_entity_id) REFERENCES organization.legal_entities (legal_entity_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.sales_quotations ADD FOREIGN KEY (currency_id) REFERENCES master_data.currencies (currency_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.sales_quotation_lines ADD FOREIGN KEY (quotation_id) REFERENCES sales.sales_quotations (quotation_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.sales_quotation_lines ADD FOREIGN KEY (product_id) REFERENCES product.products (product_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.sales_quotation_lines ADD FOREIGN KEY (uom_id) REFERENCES master_data.units_of_measure (uom_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.sales_orders ADD FOREIGN KEY (customer_id) REFERENCES sales.customers (customer_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.sales_orders ADD FOREIGN KEY (customer_site_id) REFERENCES sales.customer_sites (customer_site_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.sales_orders ADD FOREIGN KEY (dealer_id) REFERENCES sales.dealers (dealer_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.sales_orders ADD FOREIGN KEY (quotation_id) REFERENCES sales.sales_quotations (quotation_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.sales_orders ADD FOREIGN KEY (sales_representative_id) REFERENCES sales.sales_representatives (sales_representative_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.sales_orders ADD FOREIGN KEY (legal_entity_id) REFERENCES organization.legal_entities (legal_entity_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.sales_orders ADD FOREIGN KEY (currency_id) REFERENCES master_data.currencies (currency_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.sales_order_lines ADD FOREIGN KEY (sales_order_id) REFERENCES sales.sales_orders (sales_order_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.sales_order_lines ADD FOREIGN KEY (product_id) REFERENCES product.products (product_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.sales_order_lines ADD FOREIGN KEY (product_revision_id) REFERENCES product.product_revisions (product_revision_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.sales_order_lines ADD FOREIGN KEY (uom_id) REFERENCES master_data.units_of_measure (uom_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.shipments ADD FOREIGN KEY (sales_order_id) REFERENCES sales.sales_orders (sales_order_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.shipments ADD FOREIGN KEY (customer_id) REFERENCES sales.customers (customer_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.shipments ADD FOREIGN KEY (customer_site_id) REFERENCES sales.customer_sites (customer_site_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.shipments ADD FOREIGN KEY (warehouse_id) REFERENCES inventory.warehouses (warehouse_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.shipments ADD FOREIGN KEY (legal_entity_id) REFERENCES organization.legal_entities (legal_entity_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.shipments ADD FOREIGN KEY (freight_currency_id) REFERENCES master_data.currencies (currency_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.shipment_lines ADD FOREIGN KEY (shipment_id) REFERENCES sales.shipments (shipment_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.shipment_lines ADD FOREIGN KEY (sales_order_line_id) REFERENCES sales.sales_order_lines (sales_order_line_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.shipment_lines ADD FOREIGN KEY (product_id) REFERENCES product.products (product_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.shipment_lines ADD FOREIGN KEY (lot_id) REFERENCES inventory.inventory_lots (inventory_lot_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.shipment_lines ADD FOREIGN KEY (uom_id) REFERENCES master_data.units_of_measure (uom_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.sales_invoices ADD FOREIGN KEY (customer_id) REFERENCES sales.customers (customer_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.sales_invoices ADD FOREIGN KEY (customer_site_id) REFERENCES sales.customer_sites (customer_site_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.sales_invoices ADD FOREIGN KEY (sales_order_id) REFERENCES sales.sales_orders (sales_order_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.sales_invoices ADD FOREIGN KEY (shipment_id) REFERENCES sales.shipments (shipment_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.sales_invoices ADD FOREIGN KEY (legal_entity_id) REFERENCES organization.legal_entities (legal_entity_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.sales_invoices ADD FOREIGN KEY (currency_id) REFERENCES master_data.currencies (currency_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.sales_invoice_lines ADD FOREIGN KEY (sales_invoice_id) REFERENCES sales.sales_invoices (sales_invoice_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.sales_invoice_lines ADD FOREIGN KEY (sales_order_line_id) REFERENCES sales.sales_order_lines (sales_order_line_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.sales_invoice_lines ADD FOREIGN KEY (shipment_line_id) REFERENCES sales.shipment_lines (shipment_line_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.sales_invoice_lines ADD FOREIGN KEY (product_id) REFERENCES product.products (product_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.sales_invoice_lines ADD FOREIGN KEY (uom_id) REFERENCES master_data.units_of_measure (uom_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.customer_payments ADD FOREIGN KEY (customer_id) REFERENCES sales.customers (customer_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.customer_payments ADD FOREIGN KEY (legal_entity_id) REFERENCES organization.legal_entities (legal_entity_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.customer_payments ADD FOREIGN KEY (currency_id) REFERENCES master_data.currencies (currency_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.payment_allocations ADD FOREIGN KEY (customer_payment_id) REFERENCES sales.customer_payments (customer_payment_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.payment_allocations ADD FOREIGN KEY (sales_invoice_id) REFERENCES sales.sales_invoices (sales_invoice_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.sales_returns ADD FOREIGN KEY (customer_id) REFERENCES sales.customers (customer_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.sales_returns ADD FOREIGN KEY (sales_order_id) REFERENCES sales.sales_orders (sales_order_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.sales_returns ADD FOREIGN KEY (sales_invoice_id) REFERENCES sales.sales_invoices (sales_invoice_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.sales_returns ADD FOREIGN KEY (shipment_id) REFERENCES sales.shipments (shipment_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.sales_return_lines ADD FOREIGN KEY (sales_return_id) REFERENCES sales.sales_returns (sales_return_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.sales_return_lines ADD FOREIGN KEY (sales_order_line_id) REFERENCES sales.sales_order_lines (sales_order_line_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.sales_return_lines ADD FOREIGN KEY (product_id) REFERENCES product.products (product_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.sales_return_lines ADD FOREIGN KEY (lot_id) REFERENCES inventory.inventory_lots (inventory_lot_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.sales_return_lines ADD FOREIGN KEY (uom_id) REFERENCES master_data.units_of_measure (uom_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.dealer_targets ADD FOREIGN KEY (dealer_id) REFERENCES sales.dealers (dealer_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.dealer_targets ADD FOREIGN KEY (product_id) REFERENCES product.products (product_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.dealer_targets ADD FOREIGN KEY (currency_id) REFERENCES master_data.currencies (currency_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.dealer_commissions ADD FOREIGN KEY (dealer_id) REFERENCES sales.dealers (dealer_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.dealer_commissions ADD FOREIGN KEY (sales_order_id) REFERENCES sales.sales_orders (sales_order_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.dealer_commissions ADD FOREIGN KEY (sales_invoice_id) REFERENCES sales.sales_invoices (sales_invoice_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE sales.dealer_commissions ADD FOREIGN KEY (currency_id) REFERENCES master_data.currencies (currency_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE finance.chart_of_accounts ADD FOREIGN KEY (parent_account_id) REFERENCES finance.chart_of_accounts (account_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE finance.cost_centres ADD FOREIGN KEY (legal_entity_id) REFERENCES organization.legal_entities (legal_entity_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE finance.cost_centres ADD FOREIGN KEY (plant_id) REFERENCES organization.plants (plant_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE finance.cost_centres ADD FOREIGN KEY (manager_employee_id) REFERENCES organization.employees (employee_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE finance.fiscal_periods ADD FOREIGN KEY (legal_entity_id) REFERENCES organization.legal_entities (legal_entity_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE finance.journal_entries ADD FOREIGN KEY (legal_entity_id) REFERENCES organization.legal_entities (legal_entity_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE finance.journal_entries ADD FOREIGN KEY (fiscal_period_id) REFERENCES finance.fiscal_periods (fiscal_period_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE finance.journal_entries ADD FOREIGN KEY (created_by_employee_id) REFERENCES organization.employees (employee_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE finance.journal_lines ADD FOREIGN KEY (journal_entry_id) REFERENCES finance.journal_entries (journal_entry_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE finance.journal_lines ADD FOREIGN KEY (account_id) REFERENCES finance.chart_of_accounts (account_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE finance.journal_lines ADD FOREIGN KEY (cost_centre_id) REFERENCES finance.cost_centres (cost_centre_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE finance.journal_lines ADD FOREIGN KEY (currency_id) REFERENCES master_data.currencies (currency_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE finance.budgets ADD FOREIGN KEY (legal_entity_id) REFERENCES organization.legal_entities (legal_entity_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE finance.budgets ADD FOREIGN KEY (created_by_employee_id) REFERENCES organization.employees (employee_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE finance.budget_lines ADD FOREIGN KEY (budget_id) REFERENCES finance.budgets (budget_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE finance.budget_lines ADD FOREIGN KEY (fiscal_period_id) REFERENCES finance.fiscal_periods (fiscal_period_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE finance.budget_lines ADD FOREIGN KEY (account_id) REFERENCES finance.chart_of_accounts (account_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE finance.budget_lines ADD FOREIGN KEY (cost_centre_id) REFERENCES finance.cost_centres (cost_centre_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE finance.budget_lines ADD FOREIGN KEY (currency_id) REFERENCES master_data.currencies (currency_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE finance.customer_invoices ADD FOREIGN KEY (sales_invoice_id) REFERENCES sales.sales_invoices (sales_invoice_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE finance.customer_invoices ADD FOREIGN KEY (customer_id) REFERENCES sales.customers (customer_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE finance.customer_invoices ADD FOREIGN KEY (legal_entity_id) REFERENCES organization.legal_entities (legal_entity_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE finance.customer_invoices ADD FOREIGN KEY (currency_id) REFERENCES master_data.currencies (currency_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE finance.customer_receipts ADD FOREIGN KEY (customer_payment_id) REFERENCES sales.customer_payments (customer_payment_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE finance.customer_receipts ADD FOREIGN KEY (customer_id) REFERENCES sales.customers (customer_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE finance.customer_receipts ADD FOREIGN KEY (legal_entity_id) REFERENCES organization.legal_entities (legal_entity_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE finance.customer_receipts ADD FOREIGN KEY (currency_id) REFERENCES master_data.currencies (currency_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE finance.receipt_allocations ADD FOREIGN KEY (ar_receipt_id) REFERENCES finance.customer_receipts (ar_receipt_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE finance.receipt_allocations ADD FOREIGN KEY (ar_invoice_id) REFERENCES finance.customer_invoices (ar_invoice_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE finance.supplier_bills ADD FOREIGN KEY (supplier_invoice_id) REFERENCES procurement.supplier_invoices (supplier_invoice_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE finance.supplier_bills ADD FOREIGN KEY (supplier_id) REFERENCES supplier.suppliers (supplier_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE finance.supplier_bills ADD FOREIGN KEY (legal_entity_id) REFERENCES organization.legal_entities (legal_entity_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE finance.supplier_bills ADD FOREIGN KEY (currency_id) REFERENCES master_data.currencies (currency_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE finance.supplier_payments ADD FOREIGN KEY (supplier_id) REFERENCES supplier.suppliers (supplier_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE finance.supplier_payments ADD FOREIGN KEY (legal_entity_id) REFERENCES organization.legal_entities (legal_entity_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE finance.supplier_payments ADD FOREIGN KEY (currency_id) REFERENCES master_data.currencies (currency_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE finance.supplier_payment_allocations ADD FOREIGN KEY (supplier_payment_id) REFERENCES finance.supplier_payments (supplier_payment_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE finance.supplier_payment_allocations ADD FOREIGN KEY (ap_bill_id) REFERENCES finance.supplier_bills (ap_bill_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE finance.expenses ADD FOREIGN KEY (legal_entity_id) REFERENCES organization.legal_entities (legal_entity_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE finance.expenses ADD FOREIGN KEY (cost_centre_id) REFERENCES finance.cost_centres (cost_centre_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE finance.expenses ADD FOREIGN KEY (account_id) REFERENCES finance.chart_of_accounts (account_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE finance.expenses ADD FOREIGN KEY (employee_id) REFERENCES organization.employees (employee_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE finance.expenses ADD FOREIGN KEY (currency_id) REFERENCES master_data.currencies (currency_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE finance.fixed_assets ADD FOREIGN KEY (legal_entity_id) REFERENCES organization.legal_entities (legal_entity_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE finance.fixed_assets ADD FOREIGN KEY (plant_id) REFERENCES organization.plants (plant_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE finance.fixed_assets ADD FOREIGN KEY (asset_account_id) REFERENCES finance.chart_of_accounts (account_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE finance.fixed_assets ADD FOREIGN KEY (accumulated_depreciation_account_id) REFERENCES finance.chart_of_accounts (account_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE finance.fixed_assets ADD FOREIGN KEY (depreciation_expense_account_id) REFERENCES finance.chart_of_accounts (account_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE finance.asset_depreciation ADD FOREIGN KEY (fixed_asset_id) REFERENCES finance.fixed_assets (fixed_asset_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE finance.asset_depreciation ADD FOREIGN KEY (fiscal_period_id) REFERENCES finance.fiscal_periods (fiscal_period_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE finance.asset_depreciation ADD FOREIGN KEY (journal_entry_id) REFERENCES finance.journal_entries (journal_entry_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE finance.tax_transactions ADD FOREIGN KEY (legal_entity_id) REFERENCES organization.legal_entities (legal_entity_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE finance.tax_transactions ADD FOREIGN KEY (fiscal_period_id) REFERENCES finance.fiscal_periods (fiscal_period_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE finance.tax_transactions ADD FOREIGN KEY (currency_id) REFERENCES master_data.currencies (currency_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE finance.bank_accounts ADD FOREIGN KEY (legal_entity_id) REFERENCES organization.legal_entities (legal_entity_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE finance.bank_accounts ADD FOREIGN KEY (currency_id) REFERENCES master_data.currencies (currency_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE finance.bank_accounts ADD FOREIGN KEY (country_id) REFERENCES master_data.countries (country_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE finance.bank_transactions ADD FOREIGN KEY (bank_account_id) REFERENCES finance.bank_accounts (bank_account_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE finance.bank_transactions ADD FOREIGN KEY (currency_id) REFERENCES master_data.currencies (currency_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE finance.bank_reconciliations ADD FOREIGN KEY (bank_transaction_id) REFERENCES finance.bank_transactions (bank_transaction_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE finance.bank_reconciliations ADD FOREIGN KEY (journal_entry_id) REFERENCES finance.journal_entries (journal_entry_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE finance.bank_reconciliations ADD FOREIGN KEY (ar_receipt_id) REFERENCES finance.customer_receipts (ar_receipt_id) DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE finance.bank_reconciliations ADD FOREIGN KEY (supplier_payment_id) REFERENCES finance.supplier_payments (supplier_payment_id) DEFERRABLE INITIALLY IMMEDIATE;
COMMIT;
