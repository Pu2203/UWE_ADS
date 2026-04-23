"""Integration tests for TenantRepository.

Exercises the repository layer against an in-memory SQLite database
to verify CRUD and lookup operations without needing MySQL.

Author: Onel - 23036364
"""
from __future__ import annotations

import hashlib
from datetime import date

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from src.models.tenant import Tenant
from src.models.tenant_info import TenantInfo
from src.models.address import Address  # noqa: F401 — FK target
from src.models.office import Office  # noqa: F401 — FK target
from src.models.employee import Employee  # noqa: F401 — FK target
from src.repositories.tenant_repository import TenantRepository

# ---------------------------------------------------------------------------
# Schema fixture (SQLite-compatible subset)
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

CREATE TABLE IF NOT EXISTS tenant (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_by_employee_id INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'ACTIVE',
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (created_by_employee_id) REFERENCES employee(id)
);

CREATE TABLE IF NOT EXISTS tenant_info (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tenant_id INTEGER NOT NULL UNIQUE,
    address_id INTEGER,
    first_name TEXT NOT NULL,
    last_name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    phone TEXT,
    ni_cipher BLOB NOT NULL,
    ni_hash BLOB NOT NULL UNIQUE,
    dob TEXT,
    occupation TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (tenant_id) REFERENCES tenant(id)
);
"""


@pytest.fixture()
def db_session():
    engine = create_engine("sqlite:///:memory:")
    with engine.connect() as conn:
        for stmt in _SCHEMA.split(";"):
            stmt = stmt.strip()
            if stmt:
                conn.execute(text(stmt))
        conn.commit()

    # Bind the ORM metadata so mapped classes work with this engine
    from src.models.base import Base

    Base.metadata.create_all(engine)

    factory = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    session = factory()

    # Seed required FK references
    session.execute(
        text("INSERT INTO address (id, line1, city, postcode) VALUES (1, '1 Quay', 'Bristol', 'BS1 6DG')")
    )
    session.execute(
        text("INSERT INTO office (id, address_id, name) VALUES (1, 1, 'Head Office')")
    )
    session.execute(
        text(
            "INSERT INTO employee (id, office_id, employee_code, first_name, last_name, "
            "email, job_title, hired_at) "
            "VALUES (1, 1, 'EMP-001', 'System', 'Admin', 'admin@test', 'Admin', '2025-01-01')"
        )
    )
    session.commit()
    yield session
    session.close()
    engine.dispose()


def _make_ni_hash(ni: str) -> bytes:
    return hashlib.sha256(ni.upper().replace(" ", "").encode()).digest()


def _make_ni_cipher(ni: str) -> bytes:
    return ni.upper().replace(" ", "").encode()


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


class TestTenantRepository:
    def test_add_and_get_tenant(self, db_session: Session):
        repo = TenantRepository(db_session)

        tenant = Tenant(created_by_employee_id=1)
        repo.add(tenant)
        db_session.flush()

        fetched = repo.get_by_id(tenant.id)
        assert fetched is not None
        assert fetched.status == "ACTIVE"

    def test_add_profile_and_get(self, db_session: Session):
        repo = TenantRepository(db_session)

        tenant = Tenant(created_by_employee_id=1)
        repo.add(tenant)
        db_session.flush()

        profile = TenantInfo(
            tenant_id=tenant.id,
            first_name="Alice",
            last_name="Smith",
            email="alice@test.com",
            phone="07123456789",
            ni_cipher=_make_ni_cipher("AB123456C"),
            ni_hash=_make_ni_hash("AB123456C"),
            dob=date(1990, 5, 15),
            occupation="Teacher",
        )
        repo.add_profile(profile)
        db_session.flush()

        fetched = repo.get_profile(tenant.id)
        assert fetched is not None
        assert fetched.first_name == "Alice"
        assert fetched.email == "alice@test.com"

    def test_find_by_ni_hash(self, db_session: Session):
        repo = TenantRepository(db_session)

        tenant = Tenant(created_by_employee_id=1)
        repo.add(tenant)
        db_session.flush()

        ni_hash = _make_ni_hash("CD654321B")
        profile = TenantInfo(
            tenant_id=tenant.id,
            first_name="Bob",
            last_name="Jones",
            email="bob@test.com",
            phone="07111222333",
            ni_cipher=_make_ni_cipher("CD654321B"),
            ni_hash=ni_hash,
        )
        repo.add_profile(profile)
        db_session.flush()

        found = repo.find_by_ni_hash(ni_hash)
        assert found is not None
        assert found.tenant_id == tenant.id

        not_found = repo.find_by_ni_hash(_make_ni_hash("ZZ999999D"))
        assert not_found is None

    def test_find_by_email(self, db_session: Session):
        repo = TenantRepository(db_session)

        tenant = Tenant(created_by_employee_id=1)
        repo.add(tenant)
        db_session.flush()

        profile = TenantInfo(
            tenant_id=tenant.id,
            first_name="Carol",
            last_name="White",
            email="carol@test.com",
            phone="07444555666",
            ni_cipher=_make_ni_cipher("EF111111A"),
            ni_hash=_make_ni_hash("EF111111A"),
        )
        repo.add_profile(profile)
        db_session.flush()

        found = repo.find_by_email("carol@test.com")
        assert found is not None
        assert found.first_name == "Carol"

        not_found = repo.find_by_email("nobody@test.com")
        assert not_found is None

    def test_get_tenant_with_profile(self, db_session: Session):
        repo = TenantRepository(db_session)

        tenant = Tenant(created_by_employee_id=1)
        repo.add(tenant)
        db_session.flush()

        profile = TenantInfo(
            tenant_id=tenant.id,
            first_name="Dan",
            last_name="Brown",
            email="dan@test.com",
            phone="07777888999",
            ni_cipher=_make_ni_cipher("GH222222B"),
            ni_hash=_make_ni_hash("GH222222B"),
        )
        repo.add_profile(profile)
        db_session.flush()

        result = repo.get_tenant_with_profile(tenant.id)
        assert result is not None
        assert result["tenant"].id == tenant.id
        assert result["profile"].first_name == "Dan"

    def test_get_all_with_profiles(self, db_session: Session):
        repo = TenantRepository(db_session)

        for i, (name, email, ni) in enumerate(
            [
                ("Eve", "eve@test.com", "JK333333C"),
                ("Frank", "frank@test.com", "LM444444D"),
            ],
            start=1,
        ):
            tenant = Tenant(created_by_employee_id=1)
            repo.add(tenant)
            db_session.flush()
            profile = TenantInfo(
                tenant_id=tenant.id,
                first_name=name,
                last_name="Test",
                email=email,
                ni_cipher=_make_ni_cipher(ni),
                ni_hash=_make_ni_hash(ni),
            )
            repo.add_profile(profile)
        db_session.flush()

        all_records = repo.get_all_with_profiles()
        assert len(all_records) >= 2

    def test_search_by_name(self, db_session: Session):
        repo = TenantRepository(db_session)

        tenant = Tenant(created_by_employee_id=1)
        repo.add(tenant)
        db_session.flush()

        profile = TenantInfo(
            tenant_id=tenant.id,
            first_name="Gina",
            last_name="Marquez",
            email="gina@test.com",
            ni_cipher=_make_ni_cipher("NP555555A"),
            ni_hash=_make_ni_hash("NP555555A"),
        )
        repo.add_profile(profile)
        db_session.flush()

        results = repo.search_by_name("Gin")
        assert any(p.first_name == "Gina" for p in results)

        results_last = repo.search_by_name("marq")
        assert any(p.last_name == "Marquez" for p in results_last)

        results_none = repo.search_by_name("Zzzzz")
        assert len(results_none) == 0

    def test_update_profile(self, db_session: Session):
        repo = TenantRepository(db_session)

        tenant = Tenant(created_by_employee_id=1)
        repo.add(tenant)
        db_session.flush()

        profile = TenantInfo(
            tenant_id=tenant.id,
            first_name="Hank",
            last_name="Lee",
            email="hank@test.com",
            phone="07000111222",
            ni_cipher=_make_ni_cipher("QR666666B"),
            ni_hash=_make_ni_hash("QR666666B"),
            occupation="Plumber",
        )
        repo.add_profile(profile)
        db_session.flush()

        profile.occupation = "Electrician"
        repo.update_profile(profile)
        db_session.flush()

        refreshed = repo.get_profile(tenant.id)
        assert refreshed.occupation == "Electrician"