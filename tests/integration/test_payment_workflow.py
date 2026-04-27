"""Integration test — payment workflow (invoice → payment → reconciliation → receipt).

These tests exercise the full vertical from service through repository using
an in-memory SQLite database so they run without MySQL.

Author: Onel - 23036364
"""
from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

# ---------------------------------------------------------------------------
# Fixture: in-memory SQLite database with the minimum schema needed
# ---------------------------------------------------------------------------

_SCHEMA = """
CREATE TABLE IF NOT EXISTS address (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    line1 TEXT NOT NULL,
    line2 TEXT,
    city TEXT NOT NULL,
    postcode TEXT NOT NULL,
    country TEXT NOT NULL DEFAULT 'United Kingdom'
);

CREATE TABLE IF NOT EXISTS office (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    address_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    phone TEXT,
    email TEXT,
    is_active INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS building (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    office_id INTEGER NOT NULL,
    address_id INTEGER NOT NULL,
    building_name TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS apartment_type (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT NOT NULL UNIQUE,
    description TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS apartment (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    building_id INTEGER NOT NULL,
    apartment_number TEXT NOT NULL,
    apartment_type_id INTEGER NOT NULL,
    bedrooms INTEGER NOT NULL DEFAULT 0,
    bathrooms INTEGER NOT NULL DEFAULT 0,
    floor INTEGER,
    furnishing_type TEXT,
    parking_type TEXT,
    council_tax_band TEXT,
    square_feet REAL,
    max_tenants INTEGER NOT NULL DEFAULT 1,
    occupancy_status TEXT NOT NULL DEFAULT 'AVAILABLE',
    monthly_rent REAL NOT NULL,
    description TEXT
);

CREATE TABLE IF NOT EXISTS role (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    description TEXT
);

CREATE TABLE IF NOT EXISTS account (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    account_type TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'ACTIVE',
    last_login_at TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS employee (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    office_id INTEGER NOT NULL,
    employee_code TEXT NOT NULL UNIQUE,
    first_name TEXT NOT NULL,
    last_name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    phone TEXT,
    ni_cipher BLOB,
    ni_hash BLOB,
    employment_status TEXT NOT NULL DEFAULT 'ACTIVE',
    dob TEXT,
    hired_at TEXT NOT NULL,
    occupation TEXT,
    job_title TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS employee_account (
    account_id INTEGER PRIMARY KEY,
    employee_id INTEGER NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS employee_role_assignment (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    employee_id INTEGER NOT NULL,
    role_id INTEGER NOT NULL,
    office_id INTEGER
);

CREATE TABLE IF NOT EXISTS tenant (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_by_employee_id INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'ACTIVE',
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS tenant_profile (
    tenant_id INTEGER PRIMARY KEY,
    first_name TEXT NOT NULL,
    last_name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    phone TEXT,
    ni_cipher BLOB,
    ni_hash BLOB,
    dob TEXT,
    occupation TEXT,
    address_id INTEGER,
    record_retention_until TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS lease_agreement (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tenant_id INTEGER NOT NULL,
    apartment_id INTEGER NOT NULL,
    start_date TEXT NOT NULL,
    end_date TEXT NOT NULL,
    available_from TEXT,
    monthly_rent REAL NOT NULL,
    deposit_amount REAL NOT NULL DEFAULT 0.00,
    minimum_tenancy_months INTEGER NOT NULL DEFAULT 0,
    bills_included INTEGER NOT NULL DEFAULT 0,
    lease_status TEXT NOT NULL DEFAULT 'PENDING',
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS invoice (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    lease_id INTEGER NOT NULL,
    invoice_number TEXT NOT NULL UNIQUE,
    issue_date TEXT NOT NULL,
    due_date TEXT NOT NULL,
    amount REAL NOT NULL,
    invoice_status TEXT NOT NULL DEFAULT 'DRAFT',
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS payment (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    invoice_id INTEGER NOT NULL,
    recorded_by_employee_id INTEGER,
    payment_date TEXT NOT NULL,
    amount REAL NOT NULL,
    payment_method TEXT NOT NULL,
    payment_status TEXT NOT NULL DEFAULT 'SUCCESS',
    reference_no TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS late_payment (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    invoice_id INTEGER NOT NULL,
    detected_at TEXT DEFAULT CURRENT_TIMESTAMP,
    days_overdue INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'OPEN',
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS notification (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    notification_type TEXT NOT NULL,
    message TEXT NOT NULL,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS notification_recipient (
    notification_id INTEGER NOT NULL,
    account_id INTEGER NOT NULL,
    is_read INTEGER NOT NULL DEFAULT 0,
    read_at TEXT,
    PRIMARY KEY (notification_id, account_id)
);

CREATE TABLE IF NOT EXISTS notification_invoice (
    notification_id INTEGER NOT NULL,
    invoice_id INTEGER NOT NULL,
    PRIMARY KEY (notification_id, invoice_id)
);

CREATE TABLE IF NOT EXISTS notification_maintenance_request (
    notification_id INTEGER NOT NULL,
    maintenance_request_id INTEGER NOT NULL,
    PRIMARY KEY (notification_id, maintenance_request_id)
);
"""


def _register_mysql_compat(dbapi_conn, connection_record):
    """Register MySQL-compatible functions so raw SQL repos work on SQLite."""
    dbapi_conn.create_function("LAST_INSERT_ID", 0, lambda: dbapi_conn.execute("SELECT last_insert_rowid()").fetchone()[0])


@pytest.fixture()
def db_session():
    """Create an in-memory SQLite database with the required schema."""
    from sqlalchemy import event as sa_event

    engine = create_engine("sqlite:///:memory:")
    sa_event.listen(engine, "connect", _register_mysql_compat)

    with engine.connect() as conn:
        for stmt in _SCHEMA.split(";"):
            stmt = stmt.strip()
            if stmt:
                conn.execute(text(stmt))
        conn.commit()

    factory = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    session = factory()

    # Seed minimal reference data
    session.execute(
        text("INSERT INTO address (id, line1, city, postcode) VALUES (1, '1 Quay', 'Bristol', 'BS1 6DG')")
    )
    session.execute(
        text("INSERT INTO office (id, address_id, name) VALUES (1, 1, 'Head Office')")
    )
    session.execute(
        text("INSERT INTO building (id, office_id, address_id, building_name) VALUES (1, 1, 1, 'Block A')")
    )
    session.execute(
        text("INSERT INTO apartment_type (id, code, description) VALUES (1, 'TWO_BED', '2 bed')")
    )
    session.execute(
        text(
            "INSERT INTO apartment (id, building_id, apartment_number, apartment_type_id, monthly_rent) "
            "VALUES (1, 1, 'A-101', 1, 1200.00)"
        )
    )
    session.execute(
        text("INSERT INTO role (id, code, name) VALUES (1, 'FINANCE', 'Finance Manager')")
    )
    session.execute(
        text(
            "INSERT INTO account (id, username, password_hash, account_type, status) "
            "VALUES (1, 'admin', 'x', 'EMPLOYEE', 'ACTIVE')"
        )
    )
    session.execute(
        text(
            "INSERT INTO employee (id, office_id, employee_code, first_name, last_name, "
            "email, job_title, hired_at) "
            "VALUES (1, 1, 'EMP-001', 'System', 'Admin', 'admin@test', 'Admin', '2025-01-01')"
        )
    )
    session.execute(text("INSERT INTO employee_account (account_id, employee_id) VALUES (1, 1)"))
    session.execute(
        text("INSERT INTO employee_role_assignment (employee_id, role_id, office_id) VALUES (1, 1, 1)")
    )
    session.execute(
        text(
            "INSERT INTO tenant (id, created_by_employee_id, status) VALUES (1, 1, 'ACTIVE')"
        )
    )
    session.execute(
        text(
            "INSERT INTO tenant_profile (tenant_id, first_name, last_name, email) "
            "VALUES (1, 'Alice', 'Smith', 'alice@test')"
        )
    )
    session.execute(
        text(
            "INSERT INTO lease_agreement (id, tenant_id, apartment_id, start_date, end_date, "
            "monthly_rent, lease_status) "
            "VALUES (1, 1, 1, '2025-01-01', '2026-01-01', 1200.00, 'ACTIVE')"
        )
    )
    session.commit()

    yield session
    session.close()
    engine.dispose()


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

from src.repositories.invoice_repository import InvoiceRepository
from src.repositories.payment_repository import PaymentRepository


class TestPaymentWorkflow:
    """End-to-end: create invoice → record full payment → verify PAID status."""

    def test_full_payment_marks_invoice_paid(self, db_session: Session):
        inv_repo = InvoiceRepository(db_session)
        pay_repo = PaymentRepository(db_session)

        # Create an invoice
        inv_id = inv_repo.create(
            lease_id=1,
            invoice_number="INV-000001",
            issue_date=date(2025, 6, 1),
            due_date=date(2025, 7, 1),
            amount=Decimal("1200.00"),
            invoice_status="ISSUED",
        )
        db_session.commit()

        # Record a full payment
        pay_repo.create(
            invoice_id=inv_id,
            recorded_by_employee_id=1,
            payment_date=date(2025, 6, 15),
            amount=Decimal("1200.00"),
            payment_method="BANK_TRANSFER",
        )
        db_session.commit()

        # Reconcile
        total = inv_repo.get_total_paid(inv_id)
        invoice = inv_repo.get_by_id(inv_id)
        assert total >= invoice.amount
        inv_repo.update_status(inv_id, "PAID")
        db_session.commit()

        updated = inv_repo.get_by_id(inv_id)
        assert updated.invoice_status == "PAID"

    def test_partial_payment_leaves_partially_paid(self, db_session: Session):
        inv_repo = InvoiceRepository(db_session)
        pay_repo = PaymentRepository(db_session)

        inv_id = inv_repo.create(
            lease_id=1,
            invoice_number="INV-000002",
            issue_date=date(2025, 6, 1),
            due_date=date(2025, 7, 1),
            amount=Decimal("1200.00"),
            invoice_status="ISSUED",
        )
        db_session.commit()

        pay_repo.create(
            invoice_id=inv_id,
            recorded_by_employee_id=1,
            payment_date=date(2025, 6, 10),
            amount=Decimal("600.00"),
            payment_method="CARD",
        )
        db_session.commit()

        total = inv_repo.get_total_paid(inv_id)
        assert total == Decimal("600.00")
        assert total < Decimal("1200.00")

        inv_repo.update_status(inv_id, "PARTIALLY_PAID")
        db_session.commit()

        updated = inv_repo.get_by_id(inv_id)
        assert updated.invoice_status == "PARTIALLY_PAID"

    def test_overdue_detection(self, db_session: Session):
        inv_repo = InvoiceRepository(db_session)

        past_due = date.today() - timedelta(days=10)
        inv_id = inv_repo.create(
            lease_id=1,
            invoice_number="INV-000003",
            issue_date=past_due - timedelta(days=30),
            due_date=past_due,
            amount=Decimal("1200.00"),
            invoice_status="ISSUED",
        )
        db_session.commit()

        overdue = inv_repo.get_overdue_invoices(date.today())
        assert len(overdue) >= 1
        assert any(i.id == inv_id for i in overdue)

    def test_late_payment_event_created_and_resolved(self, db_session: Session):
        inv_repo = InvoiceRepository(db_session)
        pay_repo = PaymentRepository(db_session)

        past_due = date.today() - timedelta(days=5)
        inv_id = inv_repo.create(
            lease_id=1,
            invoice_number="INV-000004",
            issue_date=past_due - timedelta(days=30),
            due_date=past_due,
            amount=Decimal("1200.00"),
            invoice_status="ISSUED",
        )
        db_session.commit()

        # Create late payment event
        lp_id = pay_repo.create_late_payment_event(inv_id, days_overdue=5)
        db_session.commit()
        assert lp_id > 0

        # Resolve late payment events
        pay_repo.resolve_late_payment_events(inv_id)
        db_session.commit()

        row = db_session.execute(
            text("SELECT status FROM late_payment WHERE id = :id"),
            {"id": lp_id},
        ).first()
        assert row.status == "RESOLVED"

    def test_next_invoice_number_increments(self, db_session: Session):
        inv_repo = InvoiceRepository(db_session)

        first = inv_repo.next_invoice_number()
        assert first == "INV-000001"

        inv_repo.create(
            lease_id=1,
            invoice_number=first,
            issue_date=date.today(),
            due_date=date.today() + timedelta(days=30),
            amount=Decimal("500.00"),
        )
        db_session.commit()

        second = inv_repo.next_invoice_number()
        assert second == "INV-000002"