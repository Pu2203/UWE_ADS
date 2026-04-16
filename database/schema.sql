DROP DATABASE IF EXISTS pams;
CREATE DATABASE pams
  DEFAULT CHARACTER SET utf8mb4
  DEFAULT COLLATE utf8mb4_0900_ai_ci;

USE pams;

-- =========================================================
-- 1. ADDRESS / OFFICE / ROLE
-- =========================================================

CREATE TABLE address (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    line1 VARCHAR(200) NOT NULL,
    line2 VARCHAR(200) NULL,
    city VARCHAR(100) NOT NULL,
    country VARCHAR(100) NOT NULL DEFAULT 'United Kingdom',
    postal_code VARCHAR(20) NOT NULL
) ENGINE=InnoDB;

CREATE TABLE office (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    address_id BIGINT UNSIGNED NOT NULL,
    name VARCHAR(150) NOT NULL,
    phone VARCHAR(30) NULL,
    email VARCHAR(150) NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    CONSTRAINT fk_office_address
        FOREIGN KEY (address_id) REFERENCES address(id)
) ENGINE=InnoDB;

CREATE TABLE role (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    code VARCHAR(50) NOT NULL,
    name VARCHAR(100) NOT NULL,
    description VARCHAR(255) NULL,
    CONSTRAINT uq_role_code UNIQUE (code)
) ENGINE=InnoDB;

-- =========================================================
-- 2. EMPLOYEE + ACCOUNT
-- =========================================================

CREATE TABLE employee (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    office_id BIGINT UNSIGNED NOT NULL,
    employee_code VARCHAR(30) NOT NULL,
    first_name VARCHAR(100) NOT NULL,
    last_name VARCHAR(100) NOT NULL,
    email VARCHAR(150) NOT NULL,
    phone VARCHAR(30) NULL,
    job_title VARCHAR(100) NOT NULL,
    employment_status ENUM('ACTIVE', 'SUSPENDED', 'LEFT') NOT NULL DEFAULT 'ACTIVE',
    hired_at DATE NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_employee_office
        FOREIGN KEY (office_id) REFERENCES office(id),
    CONSTRAINT uq_employee_code UNIQUE (employee_code),
    CONSTRAINT uq_employee_email UNIQUE (email)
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
    CONSTRAINT uq_account_username UNIQUE (username)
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
        FOREIGN KEY (office_id) REFERENCES office(id)
) ENGINE=InnoDB;

CREATE TABLE audit_log (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    account_id BIGINT UNSIGNED NOT NULL,
    action VARCHAR(100) NOT NULL,
    entity_type VARCHAR(100) NOT NULL,
    entity_id BIGINT UNSIGNED NULL,
    detail JSON NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_audit_log_account
        FOREIGN KEY (account_id) REFERENCES account(id)
) ENGINE=InnoDB;

-- =========================================================
-- 3. BUILDING / UNIT
-- =========================================================

CREATE TABLE unit_type (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    code VARCHAR(50) NOT NULL,
    description VARCHAR(150) NOT NULL,
    CONSTRAINT uq_unit_type_code UNIQUE (code)
) ENGINE=InnoDB;

CREATE TABLE building (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    office_id BIGINT UNSIGNED NOT NULL,
    address_id BIGINT UNSIGNED NOT NULL,
    building_name VARCHAR(150) NOT NULL,
    CONSTRAINT fk_building_office
        FOREIGN KEY (office_id) REFERENCES office(id),
    CONSTRAINT fk_building_address
        FOREIGN KEY (address_id) REFERENCES address(id)
) ENGINE=InnoDB;

CREATE TABLE apartment_unit (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    building_id BIGINT UNSIGNED NOT NULL,
    unit_type_id BIGINT UNSIGNED NOT NULL,
    unit_number VARCHAR(20) NOT NULL,
    floor INT NULL,
    rooms INT NOT NULL,
    square_feet DECIMAL(10,2) NULL,
    monthly_rent DECIMAL(10,2) NOT NULL,
    status ENUM('AVAILABLE', 'OCCUPIED', 'MAINTENANCE', 'INACTIVE') NOT NULL DEFAULT 'AVAILABLE',
    CONSTRAINT fk_apartment_unit_building
        FOREIGN KEY (building_id) REFERENCES building(id),
    CONSTRAINT fk_apartment_unit_unit_type
        FOREIGN KEY (unit_type_id) REFERENCES unit_type(id),
    CONSTRAINT uq_apartment_unit UNIQUE (building_id, unit_number),
    CONSTRAINT chk_apartment_rooms CHECK (rooms > 0),
    CONSTRAINT chk_apartment_rent CHECK (monthly_rent >= 0)
) ENGINE=InnoDB;

-- =========================================================
-- 4. TENANT / TENANT INFO / TENANT ACCOUNT
-- =========================================================

CREATE TABLE tenant (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    status ENUM('ACTIVE', 'INACTIVE', 'BLACKLISTED') NOT NULL DEFAULT 'ACTIVE',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE tenant_info (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    tenant_id BIGINT UNSIGNED NOT NULL UNIQUE,
    address_id BIGINT UNSIGNED NULL,
    first_name VARCHAR(100) NOT NULL,
    last_name VARCHAR(100) NOT NULL,
    email VARCHAR(150) NOT NULL,
    phone VARCHAR(30) NULL,
    ni_cipher VARBINARY(255) NOT NULL,
    ni_hash BINARY(32) NOT NULL,
    dob DATE NULL,
    occupation VARCHAR(100) NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_tenant_info_tenant
        FOREIGN KEY (tenant_id) REFERENCES tenant(id) ON DELETE CASCADE,
    CONSTRAINT fk_tenant_info_address
        FOREIGN KEY (address_id) REFERENCES address(id),
    CONSTRAINT uq_tenant_info_email UNIQUE (email),
    CONSTRAINT uq_tenant_info_ni_hash UNIQUE (ni_hash)
) ENGINE=InnoDB;

CREATE TABLE tenant_account (
    account_id BIGINT UNSIGNED PRIMARY KEY,
    tenant_id BIGINT UNSIGNED NOT NULL UNIQUE,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_tenant_account_account
        FOREIGN KEY (account_id) REFERENCES account(id) ON DELETE CASCADE,
    CONSTRAINT fk_tenant_account_tenant
        FOREIGN KEY (tenant_id) REFERENCES tenant(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE tenant_application (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    office_id BIGINT UNSIGNED NOT NULL,
    unit_type_id BIGINT UNSIGNED NOT NULL,
    full_name VARCHAR(150) NOT NULL,
    email VARCHAR(150) NOT NULL,
    phone_no VARCHAR(30) NULL,
    preferred_time TIME NULL,
    preferred_date DATE NULL,
    message TEXT NULL,
    status ENUM('SUBMITTED', 'APPROVED', 'REJECTED', 'WITHDRAWN') NOT NULL DEFAULT 'SUBMITTED',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_tenant_application_office
        FOREIGN KEY (office_id) REFERENCES office(id),
    CONSTRAINT fk_tenant_application_unit_type
        FOREIGN KEY (unit_type_id) REFERENCES unit_type(id)
) ENGINE=InnoDB;

-- =========================================================
-- 5. ATTACHMENT / RIGHT TO RENT
-- =========================================================

CREATE TABLE attachment (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    file_ref VARCHAR(300) NOT NULL,
    doc_type VARCHAR(100) NOT NULL,
    mime_type VARCHAR(100) NULL,
    checksum_sha256 BINARY(32) NULL,
    retention_end_date DATE NULL
) ENGINE=InnoDB;

CREATE TABLE right_to_rent_check (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    employee_id BIGINT UNSIGNED NOT NULL,
    tenant_id BIGINT UNSIGNED NOT NULL,
    check_date DATE NOT NULL,
    method ENUM('MANUAL', 'ONLINE', 'DVS') NOT NULL,
    due_date DATE NULL,
    result ENUM('PASS', 'FAIL', 'FOLLOW_UP_REQUIRED') NOT NULL,
    retention_end_date DATE NULL,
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
    CONSTRAINT fk_right_to_rent_evidence_check
        FOREIGN KEY (right_to_rent_check_id) REFERENCES right_to_rent_check(id) ON DELETE CASCADE,
    CONSTRAINT fk_right_to_rent_evidence_attachment
        FOREIGN KEY (attachment_id) REFERENCES attachment(id) ON DELETE CASCADE,
    CONSTRAINT uq_right_to_rent_evidence UNIQUE (right_to_rent_check_id, attachment_id)
) ENGINE=InnoDB;

-- =========================================================
-- 6. LEASE / INVOICE / PAYMENT / DEPOSIT
-- =========================================================

CREATE TABLE lease_agreement (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    tenant_id BIGINT UNSIGNED NOT NULL,
    apartment_unit_id BIGINT UNSIGNED NOT NULL,
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    monthly_rent DECIMAL(10,2) NOT NULL,
    deposit_required DECIMAL(10,2) NOT NULL DEFAULT 0.00,
    status ENUM('PENDING', 'ACTIVE', 'ENDED', 'TERMINATED') NOT NULL DEFAULT 'PENDING',
    CONSTRAINT fk_lease_agreement_tenant
        FOREIGN KEY (tenant_id) REFERENCES tenant(id),
    CONSTRAINT fk_lease_agreement_apartment_unit
        FOREIGN KEY (apartment_unit_id) REFERENCES apartment_unit(id),
    CONSTRAINT chk_lease_dates CHECK (end_date > start_date),
    CONSTRAINT chk_lease_monthly_rent CHECK (monthly_rent >= 0),
    CONSTRAINT chk_lease_deposit_required CHECK (deposit_required >= 0)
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
    CONSTRAINT fk_early_termination_request_lease
        FOREIGN KEY (lease_id) REFERENCES lease_agreement(id) ON DELETE CASCADE,
    CONSTRAINT fk_early_termination_request_tenant
        FOREIGN KEY (tenant_id) REFERENCES tenant(id),
    CONSTRAINT fk_early_termination_request_employee
        FOREIGN KEY (approved_by_employee_id) REFERENCES employee(id),
    CONSTRAINT chk_early_termination_notice CHECK (notice_months_required >= 0),
    CONSTRAINT chk_early_termination_penalty CHECK (penalty_rate >= 0 AND penalty_rate <= 1)
) ENGINE=InnoDB;

CREATE TABLE invoice (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    lease_id BIGINT UNSIGNED NOT NULL,
    invoice_number VARCHAR(50) NOT NULL,
    issue_date DATE NOT NULL,
    due_date DATE NOT NULL,
    amount DECIMAL(10,2) NOT NULL,
    status ENUM('DRAFT', 'ISSUED', 'PARTIALLY_PAID', 'PAID', 'OVERDUE', 'CANCELLED') NOT NULL DEFAULT 'DRAFT',
    CONSTRAINT fk_invoice_lease
        FOREIGN KEY (lease_id) REFERENCES lease_agreement(id) ON DELETE CASCADE,
    CONSTRAINT uq_invoice_number UNIQUE (invoice_number),
    CONSTRAINT chk_invoice_amount CHECK (amount >= 0),
    CONSTRAINT chk_invoice_dates CHECK (due_date >= issue_date)
) ENGINE=InnoDB;

CREATE TABLE payment (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    invoice_id BIGINT UNSIGNED NOT NULL,
    recorded_by_employee_id BIGINT UNSIGNED NULL,
    amount DECIMAL(10,2) NOT NULL,
    payment_date DATE NOT NULL,
    method ENUM('CASH', 'BANK_TRANSFER', 'CARD', 'OTHER') NOT NULL,
    reference_no VARCHAR(100) NULL,
    status ENUM('PENDING', 'SUCCESS', 'FAILED', 'REFUNDED') NOT NULL DEFAULT 'SUCCESS',
    CONSTRAINT fk_payment_invoice
        FOREIGN KEY (invoice_id) REFERENCES invoice(id) ON DELETE CASCADE,
    CONSTRAINT fk_payment_employee
        FOREIGN KEY (recorded_by_employee_id) REFERENCES employee(id),
    CONSTRAINT chk_payment_amount CHECK (amount > 0)
) ENGINE=InnoDB;

CREATE TABLE late_payment_event (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    invoice_id BIGINT UNSIGNED NOT NULL,
    detected_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    days_overdue INT NOT NULL,
    status ENUM('OPEN', 'NOTIFIED', 'RESOLVED') NOT NULL DEFAULT 'OPEN',
    CONSTRAINT fk_late_payment_event_invoice
        FOREIGN KEY (invoice_id) REFERENCES invoice(id) ON DELETE CASCADE,
    CONSTRAINT chk_late_payment_days CHECK (days_overdue >= 0)
) ENGINE=InnoDB;

CREATE TABLE deposit (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    lease_id BIGINT UNSIGNED NOT NULL,
    received_date DATE NOT NULL,
    amount DECIMAL(10,2) NOT NULL,
    status ENUM('RECEIVED', 'PROTECTED', 'RETURNED', 'DISPUTED') NOT NULL DEFAULT 'RECEIVED',
    CONSTRAINT fk_deposit_lease
        FOREIGN KEY (lease_id) REFERENCES lease_agreement(id) ON DELETE CASCADE,
    CONSTRAINT chk_deposit_amount CHECK (amount >= 0)
) ENGINE=InnoDB;

-- =========================================================
-- 7. ISSUE / WORK ORDER / WORK LOG
-- =========================================================

CREATE TABLE issue (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    apartment_unit_id BIGINT UNSIGNED NOT NULL,
    tenant_id BIGINT UNSIGNED NULL,
    employee_id BIGINT UNSIGNED NULL,
    title VARCHAR(150) NOT NULL,
    issue_type ENUM('MAINTENANCE', 'COMPLAINT') NOT NULL,
    description TEXT NOT NULL,
    priority ENUM('LOW', 'MEDIUM', 'HIGH', 'CRITICAL') NOT NULL DEFAULT 'MEDIUM',
    status ENUM('NEW', 'SCHEDULED', 'IN_PROGRESS', 'RESOLVED', 'CLOSED') NOT NULL DEFAULT 'NEW',
    requested_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    resolved_at DATETIME NULL,
    CONSTRAINT fk_issue_apartment_unit
        FOREIGN KEY (apartment_unit_id) REFERENCES apartment_unit(id),
    CONSTRAINT fk_issue_tenant
        FOREIGN KEY (tenant_id) REFERENCES tenant(id),
    CONSTRAINT fk_issue_employee
        FOREIGN KEY (employee_id) REFERENCES employee(id)
) ENGINE=InnoDB;

CREATE TABLE work_order (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    issue_id BIGINT UNSIGNED NOT NULL,
    assigned_to_employee_id BIGINT UNSIGNED NULL,
    scheduled_start DATETIME NULL,
    scheduled_end DATETIME NULL,
    status ENUM('NEW', 'ASSIGNED', 'IN_PROGRESS', 'DONE', 'CANCELLED') NOT NULL DEFAULT 'NEW',
    CONSTRAINT fk_work_order_issue
        FOREIGN KEY (issue_id) REFERENCES issue(id) ON DELETE CASCADE,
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
    CONSTRAINT fk_work_log_work_order
        FOREIGN KEY (work_order_id) REFERENCES work_order(id) ON DELETE CASCADE,
    CONSTRAINT chk_work_log_minutes CHECK (minutes_spent >= 0),
    CONSTRAINT chk_work_log_times CHECK (ended_at >= started_at)
) ENGINE=InnoDB;

-- =========================================================
-- 8. LEASE ATTACHMENT
-- =========================================================

CREATE TABLE lease_attachment (
    lease_id BIGINT UNSIGNED NOT NULL,
    attachment_id BIGINT UNSIGNED NOT NULL,
    PRIMARY KEY (lease_id, attachment_id),
    CONSTRAINT fk_lease_attachment_lease
        FOREIGN KEY (lease_id) REFERENCES lease_agreement(id) ON DELETE CASCADE,
    CONSTRAINT fk_lease_attachment_attachment
        FOREIGN KEY (attachment_id) REFERENCES attachment(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- =========================================================
-- 9. OPTIONAL SEED DATA
-- =========================================================

INSERT INTO role (code, name, description) VALUES
('FRONT_DESK', 'Front-desk Staff', 'Handles tenant registration and general enquiries'),
('FINANCE_MANAGER', 'Finance Manager', 'Handles invoices, payments, and financial reports'),
('MAINTENANCE_STAFF', 'Maintenance Staff', 'Handles maintenance requests and work orders'),
('ADMIN', 'Administrator', 'Manages users and office-scoped administration'),
('MANAGER', 'Manager', 'Oversees reports and multiple locations');

CREATE TABLE notification (
  notification_id BIGINT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
  channel         ENUM('EMAIL','SMS','LETTER','IN_APP') NOT NULL,
  template_code   VARCHAR(80) NOT NULL,
  payload_json    JSON NULL,
  sent_at         TIMESTAMP NULL,
  delivery_status ENUM('PENDING','SENT','FAILED') NOT NULL DEFAULT 'PENDING',
  created_at      TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- A notification can be sent to multiple tenants (many-to-many).
CREATE TABLE notification_recipient (
  notification_id BIGINT UNSIGNED NOT NULL,
  person_id       BIGINT UNSIGNED NOT NULL,
  PRIMARY KEY (notification_id, person_id),
  CONSTRAINT fk_nr_notif FOREIGN KEY (notification_id) REFERENCES notification(notification_id) ON DELETE CASCADE,
  CONSTRAINT fk_nr_person FOREIGN KEY (person_id) REFERENCES person(person_id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- Optional contexts (3NF-friendly, avoids nullable multi-context columns)
CREATE TABLE notification_invoice (
  notification_id BIGINT UNSIGNED NOT NULL,
  invoice_id      BIGINT UNSIGNED NOT NULL,
  PRIMARY KEY (notification_id, invoice_id),
  CONSTRAINT fk_ni_notif FOREIGN KEY (notification_id) REFERENCES notification(notification_id) ON DELETE CASCADE,
  CONSTRAINT fk_ni_invoice FOREIGN KEY (invoice_id) REFERENCES invoice(invoice_id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE notification_issue (
  notification_id BIGINT UNSIGNED NOT NULL,
  issue_id        BIGINT UNSIGNED NOT NULL,
  PRIMARY KEY (notification_id, issue_id),
  CONSTRAINT fk_nis_notif FOREIGN KEY (notification_id) REFERENCES notification(notification_id) ON DELETE CASCADE,
  CONSTRAINT fk_nis_issue FOREIGN KEY (issue_id) REFERENCES issue(issue_id) ON DELETE CASCADE
) ENGINE=InnoDB;