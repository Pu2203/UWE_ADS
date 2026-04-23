DROP DATABASE IF EXISTS pams;
CREATE DATABASE pams
  DEFAULT CHARACTER SET utf8mb4
  DEFAULT COLLATE utf8mb4_0900_ai_ci;

USE pams;

CREATE TABLE address (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    line1 VARCHAR(200) NOT NULL,
    line2 VARCHAR(200) NULL,
    city VARCHAR(100) NOT NULL,
    postcode VARCHAR(20) NOT NULL,
    country VARCHAR(100) NOT NULL DEFAULT 'United Kingdom'
) ENGINE=InnoDB;

CREATE TABLE office (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    address_id BIGINT UNSIGNED NOT NULL,
    name VARCHAR(150) NOT NULL,
    phone VARCHAR(30) NULL,
    email VARCHAR(150) NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_office_address
        FOREIGN KEY (address_id) REFERENCES address(id)
) ENGINE=InnoDB;

CREATE TABLE building (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    office_id BIGINT UNSIGNED NOT NULL,
    address_id BIGINT UNSIGNED NOT NULL,
    building_name VARCHAR(150) NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_building_office
        FOREIGN KEY (office_id) REFERENCES office(id),
    CONSTRAINT fk_building_address
        FOREIGN KEY (address_id) REFERENCES address(id)
) ENGINE=InnoDB;

CREATE TABLE apartment_type (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    code VARCHAR(50) NOT NULL,
    description VARCHAR(150) NOT NULL,
    UNIQUE KEY uq_apartment_type_code (code)
) ENGINE=InnoDB;

CREATE TABLE apartment (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    building_id BIGINT UNSIGNED NOT NULL,
    apartment_number VARCHAR(20) NOT NULL,
    apartment_type_id BIGINT UNSIGNED NOT NULL,
    bedrooms INT NOT NULL DEFAULT 0,
    bathrooms INT NOT NULL DEFAULT 0,
    floor INT NULL,
    furnishing_type VARCHAR(50) NULL,
    parking_type VARCHAR(50) NULL,
    council_tax_band VARCHAR(10) NULL,
    square_feet DECIMAL(10,2) NULL,
    max_tenants INT NOT NULL DEFAULT 1,
    is_student_only BOOLEAN NOT NULL DEFAULT FALSE,
    occupancy_status ENUM('AVAILABLE', 'OCCUPIED', 'MAINTENANCE', 'INACTIVE') NOT NULL DEFAULT 'AVAILABLE',
    monthly_rent DECIMAL(10,2) NOT NULL,
    description TEXT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_apartment_building
        FOREIGN KEY (building_id) REFERENCES building(id),
    CONSTRAINT fk_apartment_type
        FOREIGN KEY (apartment_type_id) REFERENCES apartment_type(id),
    CONSTRAINT uq_apartment_number UNIQUE (building_id, apartment_number),
    CONSTRAINT chk_apartment_bedrooms CHECK (bedrooms >= 0),
    CONSTRAINT chk_apartment_bathrooms CHECK (bathrooms >= 0),
    CONSTRAINT chk_apartment_max_tenants CHECK (max_tenants > 0),
    CONSTRAINT chk_apartment_monthly_rent CHECK (monthly_rent >= 0)
) ENGINE=InnoDB;

CREATE TABLE account (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(100) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    account_type ENUM('EMPLOYEE', 'TENANT') NOT NULL,
    status ENUM('ACTIVE', 'LOCKED', 'DISABLED') NOT NULL DEFAULT 'ACTIVE',
    last_login_at DATETIME NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uq_account_username (username)
) ENGINE=InnoDB;

CREATE TABLE role (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    code VARCHAR(50) NOT NULL,
    name VARCHAR(100) NOT NULL,
    description VARCHAR(255) NULL,
    UNIQUE KEY uq_role_code (code)
) ENGINE=InnoDB;

CREATE TABLE employee (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    office_id BIGINT UNSIGNED NOT NULL,
    employee_code VARCHAR(30) NOT NULL,
    first_name VARCHAR(100) NOT NULL,
    last_name VARCHAR(100) NOT NULL,
    personal_email VARCHAR(150) NULL,
    business_email VARCHAR(150) NULL,
    phone VARCHAR(30) NULL,
    ni_cipher VARBINARY(255) NULL,
    ni_hash BINARY(32) NULL,
    employment_status ENUM('ACTIVE', 'SUSPENDED', 'LEFT') NOT NULL DEFAULT 'ACTIVE',
    dob DATE NULL,
    hired_at DATE NOT NULL,
    occupation VARCHAR(100) NULL,
    job_title VARCHAR(100) NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_employee_office
        FOREIGN KEY (office_id) REFERENCES office(id),
    UNIQUE KEY uq_employee_code (employee_code),
    UNIQUE KEY uq_employee_personal_email (personal_email),
    UNIQUE KEY uq_employee_business_email (business_email),
    UNIQUE KEY uq_employee_ni_hash (ni_hash)
) ENGINE=InnoDB;

CREATE TABLE employee_account (
    account_id BIGINT UNSIGNED PRIMARY KEY,
    employee_id BIGINT UNSIGNED NOT NULL UNIQUE,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_employee_account_account
        FOREIGN KEY (account_id) REFERENCES account(id) ON DELETE CASCADE,
    CONSTRAINT fk_employee_account_employee
        FOREIGN KEY (employee_id) REFERENCES employee(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE employee_role_assignment (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    employee_id BIGINT UNSIGNED NOT NULL,
    role_id BIGINT UNSIGNED NOT NULL,
    office_id BIGINT UNSIGNED NULL,
    assigned_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_employee_role_assignment_employee
        FOREIGN KEY (employee_id) REFERENCES employee(id) ON DELETE CASCADE,
    CONSTRAINT fk_employee_role_assignment_role
        FOREIGN KEY (role_id) REFERENCES role(id),
    CONSTRAINT fk_employee_role_assignment_office
        FOREIGN KEY (office_id) REFERENCES office(id),
    UNIQUE KEY uq_employee_role_office (employee_id, role_id, office_id)
) ENGINE=InnoDB;

CREATE TABLE password_reset_request (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    account_id BIGINT UNSIGNED NOT NULL,
    token_hash CHAR(64) NOT NULL,
    requested_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    expires_at DATETIME NOT NULL,
    used_at DATETIME NULL,
    status ENUM('PENDING', 'USED', 'EXPIRED', 'CANCELLED') NOT NULL DEFAULT 'PENDING',
    CONSTRAINT fk_password_reset_request_account
        FOREIGN KEY (account_id) REFERENCES account(id) ON DELETE CASCADE,
    UNIQUE KEY uq_password_reset_token_hash (token_hash)
) ENGINE=InnoDB;

CREATE TABLE audit_log (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    account_id BIGINT UNSIGNED NOT NULL,
    office_id BIGINT UNSIGNED NULL,
    action_type VARCHAR(100) NOT NULL,
    entity_type VARCHAR(100) NOT NULL,
    entity_id BIGINT UNSIGNED NULL,
    description TEXT NULL,
    status VARCHAR(50) NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_audit_log_account
        FOREIGN KEY (account_id) REFERENCES account(id),
    CONSTRAINT fk_audit_log_office
        FOREIGN KEY (office_id) REFERENCES office(id)
) ENGINE=InnoDB;

CREATE TABLE tenant (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    created_by_employee_id BIGINT UNSIGNED NOT NULL,
    status ENUM('ACTIVE', 'INACTIVE', 'BLACKLISTED') NOT NULL DEFAULT 'ACTIVE',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_tenant_created_by_employee
        FOREIGN KEY (created_by_employee_id) REFERENCES employee(id)
) ENGINE=InnoDB;

CREATE TABLE tenant_profile (
    tenant_id BIGINT UNSIGNED PRIMARY KEY,
    first_name VARCHAR(100) NOT NULL,
    last_name VARCHAR(100) NOT NULL,
    email VARCHAR(150) NOT NULL,
    phone VARCHAR(30) NULL,
    ni_cipher VARBINARY(255) NULL,
    ni_hash BINARY(32) NULL,
    dob DATE NULL,
    occupation VARCHAR(100) NULL,
    address_id BIGINT UNSIGNED NULL,
    record_retention_until DATE NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_tenant_profile_tenant
        FOREIGN KEY (tenant_id) REFERENCES tenant(id) ON DELETE CASCADE,
    CONSTRAINT fk_tenant_profile_address
        FOREIGN KEY (address_id) REFERENCES address(id),
    UNIQUE KEY uq_tenant_profile_email (email),
    UNIQUE KEY uq_tenant_profile_ni_hash (ni_hash)
) ENGINE=InnoDB;
CREATE TABLE lease_agreement (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    tenant_id BIGINT UNSIGNED NOT NULL,
    apartment_id BIGINT UNSIGNED NOT NULL,
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    available_from DATE NULL,
    monthly_rent DECIMAL(10,2) NOT NULL,
    deposit_amount DECIMAL(10,2) NOT NULL DEFAULT 0.00,
    minimum_tenancy_months INT NOT NULL DEFAULT 0,
    bills_included BOOLEAN NOT NULL DEFAULT FALSE,
    lease_status ENUM('PENDING', 'ACTIVE', 'ENDED', 'TERMINATED') NOT NULL DEFAULT 'PENDING',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_lease_agreement_tenant
        FOREIGN KEY (tenant_id) REFERENCES tenant(id),
    CONSTRAINT fk_lease_agreement_apartment
        FOREIGN KEY (apartment_id) REFERENCES apartment(id),
    CONSTRAINT chk_lease_dates CHECK (end_date > start_date),
    CONSTRAINT chk_lease_monthly_rent CHECK (monthly_rent >= 0),
    CONSTRAINT chk_lease_deposit_amount CHECK (deposit_amount >= 0),
    CONSTRAINT chk_lease_min_tenancy CHECK (minimum_tenancy_months >= 0)
) ENGINE=InnoDB;

CREATE TABLE lease_tenant (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    lease_id BIGINT UNSIGNED NOT NULL,
    tenant_id BIGINT UNSIGNED NOT NULL,
    is_lead_tenant BOOLEAN NOT NULL DEFAULT FALSE,
    rent_share DECIMAL(10,2) NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_lease_tenant_lease
        FOREIGN KEY (lease_id) REFERENCES lease_agreement(id) ON DELETE CASCADE,
    CONSTRAINT fk_lease_tenant_tenant
        FOREIGN KEY (tenant_id) REFERENCES tenant(id),
    CONSTRAINT uq_lease_tenant UNIQUE (lease_id, tenant_id)
) ENGINE=InnoDB;

CREATE TABLE lease_change_request (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    lease_id BIGINT UNSIGNED NOT NULL,
    tenant_id BIGINT UNSIGNED NOT NULL,
    request_type ENUM('WHOLE_TERMINATION', 'TENANT_WITHDRAWAL_REPLACEMENT_REQUIRED') NOT NULL,
    request_status ENUM('REQUESTED', 'APPROVED', 'REJECTED', 'FULFILLED') NOT NULL DEFAULT 'REQUESTED',
    proposed_move_out_date DATE NULL,
    approved_by_employee_id BIGINT UNSIGNED NULL,
    notes TEXT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_lease_change_request_lease
        FOREIGN KEY (lease_id) REFERENCES lease_agreement(id) ON DELETE CASCADE,
    CONSTRAINT fk_lease_change_request_tenant
        FOREIGN KEY (tenant_id) REFERENCES tenant(id),
    CONSTRAINT fk_lease_change_request_employee
        FOREIGN KEY (approved_by_employee_id) REFERENCES employee(id)
) ENGINE=InnoDB;

CREATE TABLE early_termination_request (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    lease_id BIGINT UNSIGNED NOT NULL,
    tenant_id BIGINT UNSIGNED NOT NULL,
    approved_by_employee_id BIGINT UNSIGNED NULL,
    request_date DATE NOT NULL,
    proposed_move_out_date DATE NOT NULL,
    notice_months_required INT NOT NULL DEFAULT 1,
    penalty_rate DECIMAL(5,4) NOT NULL DEFAULT 0.0500,
    status ENUM('REQUESTED', 'APPROVED', 'REJECTED', 'CANCELLED') NOT NULL DEFAULT 'REQUESTED',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_early_termination_request_lease
        FOREIGN KEY (lease_id) REFERENCES lease_agreement(id) ON DELETE CASCADE,
    CONSTRAINT fk_early_termination_request_tenant
        FOREIGN KEY (tenant_id) REFERENCES tenant(id),
    CONSTRAINT fk_early_termination_request_employee
        FOREIGN KEY (approved_by_employee_id) REFERENCES employee(id),
    CONSTRAINT chk_early_termination_notice CHECK (notice_months_required >= 0),
    CONSTRAINT chk_early_termination_penalty CHECK (penalty_rate >= 0 AND penalty_rate <= 1)
) ENGINE=InnoDB;

CREATE TABLE deposit (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    lease_id BIGINT UNSIGNED NOT NULL,
    received_date DATE NOT NULL,
    amount DECIMAL(10,2) NOT NULL,
    status ENUM('RECEIVED', 'PROTECTED', 'RETURNED', 'DISPUTED') NOT NULL DEFAULT 'RECEIVED',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_deposit_lease
        FOREIGN KEY (lease_id) REFERENCES lease_agreement(id) ON DELETE CASCADE,
    CONSTRAINT uq_deposit_lease UNIQUE (lease_id),
    CONSTRAINT chk_deposit_amount CHECK (amount >= 0)
) ENGINE=InnoDB;

CREATE TABLE invoice (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    lease_id BIGINT UNSIGNED NOT NULL,
    invoice_number VARCHAR(50) NOT NULL,
    issue_date DATE NOT NULL,
    due_date DATE NOT NULL,
    amount DECIMAL(10,2) NOT NULL,
    invoice_status ENUM('DRAFT', 'ISSUED', 'PARTIALLY_PAID', 'PAID', 'OVERDUE', 'CANCELLED') NOT NULL DEFAULT 'DRAFT',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_invoice_lease
        FOREIGN KEY (lease_id) REFERENCES lease_agreement(id) ON DELETE CASCADE,
    UNIQUE KEY uq_invoice_number (invoice_number),
    CONSTRAINT chk_invoice_amount CHECK (amount >= 0),
    CONSTRAINT chk_invoice_due_date CHECK (due_date >= issue_date)
) ENGINE=InnoDB;

CREATE TABLE payment (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    invoice_id BIGINT UNSIGNED NOT NULL,
    recorded_by_employee_id BIGINT UNSIGNED NULL,
    payment_date DATE NOT NULL,
    amount DECIMAL(10,2) NOT NULL,
    payment_method ENUM('CASH', 'BANK_TRANSFER', 'CARD', 'OTHER') NOT NULL,
    payment_status ENUM('PENDING', 'SUCCESS', 'FAILED', 'REFUNDED') NOT NULL DEFAULT 'SUCCESS',
    reference_no VARCHAR(100) NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_payment_invoice
        FOREIGN KEY (invoice_id) REFERENCES invoice(id) ON DELETE CASCADE,
    CONSTRAINT fk_payment_employee
        FOREIGN KEY (recorded_by_employee_id) REFERENCES employee(id),
    CONSTRAINT chk_payment_amount CHECK (amount > 0)
) ENGINE=InnoDB;

CREATE TABLE late_payment (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    invoice_id BIGINT UNSIGNED NOT NULL,
    detected_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    days_overdue INT NOT NULL,
    status ENUM('OPEN', 'NOTIFIED', 'RESOLVED') NOT NULL DEFAULT 'OPEN',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_late_payment_invoice
        FOREIGN KEY (invoice_id) REFERENCES invoice(id) ON DELETE CASCADE,
    CONSTRAINT chk_late_payment_days CHECK (days_overdue >= 0)
) ENGINE=InnoDB;

CREATE TABLE complaint (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    tenant_id BIGINT UNSIGNED NOT NULL,
    apartment_id BIGINT UNSIGNED NULL,
    handled_by_employee_id BIGINT UNSIGNED NULL,
    description TEXT NOT NULL,
    date_submitted DATE NOT NULL,
    complaint_status ENUM('OPEN', 'IN_PROGRESS', 'RESOLVED', 'CLOSED') NOT NULL DEFAULT 'OPEN',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    closed_at DATETIME NULL,
    CONSTRAINT fk_complaint_tenant
        FOREIGN KEY (tenant_id) REFERENCES tenant(id),
    CONSTRAINT fk_complaint_apartment
        FOREIGN KEY (apartment_id) REFERENCES apartment(id),
    CONSTRAINT fk_complaint_employee
        FOREIGN KEY (handled_by_employee_id) REFERENCES employee(id)
) ENGINE=InnoDB;

CREATE TABLE maintenance_request (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    apartment_id BIGINT UNSIGNED NOT NULL,
    tenant_id BIGINT UNSIGNED NULL,
    reported_by_employee_id BIGINT UNSIGNED NULL,
    description TEXT NOT NULL,
    priority ENUM('LOW', 'MEDIUM', 'HIGH', 'CRITICAL') NOT NULL DEFAULT 'MEDIUM',
    request_status ENUM('NEW', 'SCHEDULED', 'IN_PROGRESS', 'RESOLVED', 'CLOSED') NOT NULL DEFAULT 'NEW',
    date_reported DATE NOT NULL,
    scheduled_date DATE NULL,
    resolved_date DATE NULL,
    resolved_cost DECIMAL(10,2) NULL,
    time_taken_hours DECIMAL(10,2) NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_maintenance_request_apartment
        FOREIGN KEY (apartment_id) REFERENCES apartment(id),
    CONSTRAINT fk_maintenance_request_tenant
        FOREIGN KEY (tenant_id) REFERENCES tenant(id),
    CONSTRAINT fk_maintenance_request_employee
        FOREIGN KEY (reported_by_employee_id) REFERENCES employee(id),
    CONSTRAINT chk_maintenance_cost CHECK (resolved_cost IS NULL OR resolved_cost >= 0),
    CONSTRAINT chk_maintenance_hours CHECK (time_taken_hours IS NULL OR time_taken_hours >= 0)
) ENGINE=InnoDB;

CREATE TABLE work_order (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    maintenance_request_id BIGINT UNSIGNED NOT NULL,
    assigned_to_employee_id BIGINT UNSIGNED NOT NULL,
    scheduled_start DATETIME NULL,
    scheduled_end DATETIME NULL,
    status ENUM('NEW', 'ASSIGNED', 'IN_PROGRESS', 'DONE', 'CANCELLED') NOT NULL DEFAULT 'NEW',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_work_order_maintenance_request
        FOREIGN KEY (maintenance_request_id) REFERENCES maintenance_request(id) ON DELETE CASCADE,
    CONSTRAINT fk_work_order_employee
        FOREIGN KEY (assigned_to_employee_id) REFERENCES employee(id)
) ENGINE=InnoDB;

CREATE TABLE work_log (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    work_order_id BIGINT UNSIGNED NOT NULL,
    started_at DATETIME NOT NULL,
    ended_at DATETIME NOT NULL,
    minutes_spent INT NOT NULL,
    notes TEXT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_work_log_work_order
        FOREIGN KEY (work_order_id) REFERENCES work_order(id) ON DELETE CASCADE,
    CONSTRAINT chk_work_log_minutes CHECK (minutes_spent >= 0),
    CONSTRAINT chk_work_log_times CHECK (ended_at >= started_at)
) ENGINE=InnoDB;

CREATE TABLE attachment (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    file_ref VARCHAR(300) NOT NULL,
    doc_type VARCHAR(100) NOT NULL,
    mime_type VARCHAR(100) NULL,
    checksum_sha256 BINARY(32) NULL,
    retention_end_date DATE NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE lease_attachment (
    lease_id BIGINT UNSIGNED NOT NULL,
    attachment_id BIGINT UNSIGNED NOT NULL,
    PRIMARY KEY (lease_id, attachment_id),
    CONSTRAINT fk_lease_attachment_lease
        FOREIGN KEY (lease_id) REFERENCES lease_agreement(id) ON DELETE CASCADE,
    CONSTRAINT fk_lease_attachment_attachment
        FOREIGN KEY (attachment_id) REFERENCES attachment(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE right_to_rent_check (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    employee_id BIGINT UNSIGNED NOT NULL,
    tenant_id BIGINT UNSIGNED NOT NULL,
    check_date DATE NOT NULL,
    method ENUM('MANUAL', 'ONLINE', 'DVS') NOT NULL,
    due_date DATE NULL,
    retention_end_date DATE NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_right_to_rent_check_employee
        FOREIGN KEY (employee_id) REFERENCES employee(id),
    CONSTRAINT fk_right_to_rent_check_tenant
        FOREIGN KEY (tenant_id) REFERENCES tenant(id)
) ENGINE=InnoDB;

CREATE TABLE right_to_rent_evidence (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    right_to_rent_check_id BIGINT UNSIGNED NOT NULL,
    attachment_id BIGINT UNSIGNED NOT NULL,
    immutable_hash BINARY(32) NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_right_to_rent_evidence_check
        FOREIGN KEY (right_to_rent_check_id) REFERENCES right_to_rent_check(id) ON DELETE CASCADE,
    CONSTRAINT fk_right_to_rent_evidence_attachment
        FOREIGN KEY (attachment_id) REFERENCES attachment(id) ON DELETE CASCADE,
    UNIQUE KEY uq_right_to_rent_evidence (right_to_rent_check_id, attachment_id)
) ENGINE=InnoDB;

CREATE TABLE notification (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    notification_type VARCHAR(50) NOT NULL,
    message TEXT NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE notification_recipient (
    notification_id BIGINT UNSIGNED NOT NULL,
    account_id BIGINT UNSIGNED NOT NULL,
    is_read BOOLEAN NOT NULL DEFAULT FALSE,
    read_at DATETIME NULL,
    PRIMARY KEY (notification_id, account_id),
    CONSTRAINT fk_notification_recipient_notification
        FOREIGN KEY (notification_id) REFERENCES notification(id) ON DELETE CASCADE,
    CONSTRAINT fk_notification_recipient_account
        FOREIGN KEY (account_id) REFERENCES account(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE notification_invoice (
    notification_id BIGINT UNSIGNED NOT NULL,
    invoice_id BIGINT UNSIGNED NOT NULL,
    PRIMARY KEY (notification_id, invoice_id),
    CONSTRAINT fk_notification_invoice_notification
        FOREIGN KEY (notification_id) REFERENCES notification(id) ON DELETE CASCADE,
    CONSTRAINT fk_notification_invoice_invoice
        FOREIGN KEY (invoice_id) REFERENCES invoice(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE notification_maintenance_request (
    notification_id BIGINT UNSIGNED NOT NULL,
    maintenance_request_id BIGINT UNSIGNED NOT NULL,
    PRIMARY KEY (notification_id, maintenance_request_id),
    CONSTRAINT fk_notification_maintenance_request_notification
        FOREIGN KEY (notification_id) REFERENCES notification(id) ON DELETE CASCADE,
    CONSTRAINT fk_notification_maintenance_request_request
        FOREIGN KEY (maintenance_request_id) REFERENCES maintenance_request(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE OR REPLACE VIEW vw_apartment_occupancy AS
SELECT
    o.id AS office_id,
    o.name AS office_name,
    COUNT(a.id) AS total_apartments,
    SUM(CASE WHEN a.occupancy_status = 'OCCUPIED' THEN 1 ELSE 0 END) AS occupied_apartments,
    SUM(CASE WHEN a.occupancy_status = 'AVAILABLE' THEN 1 ELSE 0 END) AS available_apartments,
    SUM(CASE WHEN a.occupancy_status = 'MAINTENANCE' THEN 1 ELSE 0 END) AS maintenance_apartments
FROM office o
JOIN building b ON b.office_id = o.id
JOIN apartment a ON a.building_id = b.id
GROUP BY o.id, o.name;

CREATE OR REPLACE VIEW vw_financial_report AS
SELECT
    o.id AS office_id,
    o.name AS office_name,
    COUNT(DISTINCT i.id) AS total_invoices,
    COALESCE(SUM(i.amount), 0) AS total_invoiced,
    COALESCE(SUM(CASE WHEN i.invoice_status IN ('PAID', 'PARTIALLY_PAID') THEN i.amount ELSE 0 END), 0) AS invoiced_paid_or_partial,
    COALESCE(SUM(p.amount), 0) AS total_payments_received,
    COALESCE(SUM(CASE WHEN i.invoice_status IN ('ISSUED', 'OVERDUE', 'PARTIALLY_PAID') THEN i.amount ELSE 0 END), 0) AS outstanding_amount
FROM office o
JOIN building b ON b.office_id = o.id
JOIN apartment a ON a.building_id = b.id
JOIN lease_agreement l ON l.apartment_id = a.id
LEFT JOIN invoice i ON i.lease_id = l.id
LEFT JOIN payment p ON p.invoice_id = i.id AND p.payment_status = 'SUCCESS'
GROUP BY o.id, o.name;

CREATE OR REPLACE VIEW vw_maintenance_report AS
SELECT
    o.id AS office_id,
    o.name AS office_name,
    COUNT(mr.id) AS total_requests,
    SUM(CASE WHEN mr.request_status IN ('RESOLVED', 'CLOSED') THEN 1 ELSE 0 END) AS resolved_requests,
    COALESCE(SUM(mr.resolved_cost), 0) AS total_maintenance_cost,
    COALESCE(SUM(mr.time_taken_hours), 0) AS total_time_taken_hours
FROM office o
JOIN building b ON b.office_id = o.id
JOIN apartment a ON a.building_id = b.id
JOIN maintenance_request mr ON mr.apartment_id = a.id
GROUP BY o.id, o.name;

INSERT INTO role (code, name, description) VALUES
('FRONT_DESK', 'Front Desk Staff', 'Handles tenant records, complaints and apartment viewing'),
('FINANCE', 'Financial Manager', 'Handles invoices, payments and financial reports'),
('MAINTENANCE', 'Maintenance Staff', 'Handles maintenance requests, worker assignment and maintenance reports'),
('ADMIN', 'Admin', 'Manages accounts, roles and system logs'),
('MANAGER', 'Manager', 'Views summary reports across locations');
