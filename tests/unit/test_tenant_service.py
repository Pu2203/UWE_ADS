from __future__ import annotations

from datetime import date, datetime
import sys
import types

import pytest

_fake_session_manager = types.ModuleType("src.database.session_manager")
_fake_session_manager.get_session = lambda: None
sys.modules.setdefault("src.database.session_manager", _fake_session_manager)

import src.services.tenant_service as tenant_service_module
from src.core.exceptions import DuplicateError, NotFoundError, OperationNotAllowedError, ValidationError
from src.repositories.tenant_repository import TenantRecord
from src.services.tenant_service import TenantData
from src.services.tenant_service import TenantService


class _FakeSession:
    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


class _FakeRepo:
    def __init__(self, records: list[TenantRecord] | None = None) -> None:
        self.records = records or []
        self.employee_id_by_account = 31
        self.created_tenant_payload = None
        self.created_profile_payload = None
        self.updated_profile_payload = None
        self.updated_status_payload = None
        self.last_list_kwargs: dict[str, object] = {}
        self.email_exists_result = False
        self.ni_hash_exists_result = False

    def list(self, **kwargs):
        self.last_list_kwargs = dict(kwargs)
        return list(self.records)

    def get_by_id(self, tenant_id, office_id=None):
        _ = office_id
        return next((item for item in self.records if item.id == tenant_id), None)

    def get_employee_id_by_account(self, account_id, office_id=None):
        _ = (account_id, office_id)
        return self.employee_id_by_account

    def email_exists(self, email, exclude_tenant_id=None):
        _ = (email, exclude_tenant_id)
        return self.email_exists_result

    def ni_hash_exists(self, ni_hash, exclude_tenant_id=None):
        _ = (ni_hash, exclude_tenant_id)
        return self.ni_hash_exists_result

    def create_tenant(self, created_by_employee_id, status="ACTIVE"):
        self.created_tenant_payload = {
            "created_by_employee_id": created_by_employee_id,
            "status": status,
        }
        return 101

    def create_profile(self, **kwargs):
        self.created_profile_payload = dict(kwargs)

    def update_profile(self, **kwargs):
        self.updated_profile_payload = dict(kwargs)

    def update_status(self, tenant_id, status):
        self.updated_status_payload = {"tenant_id": tenant_id, "status": status}


def _sample_record(tenant_id: int = 7, status: str = "ACTIVE") -> TenantRecord:
    return TenantRecord(
        id=tenant_id,
        first_name="Alice",
        last_name="Smith",
        email="alice@example.com",
        phone="07123 456789",
        occupation="Engineer",
        status=status,
        dob=date(2000, 1, 15),
        created_by_employee_id=44,
        created_at=datetime(2026, 4, 23, 10, 0),
        created_by_label="System Admin (#44)",
        lease_count=2,
        active_lease_count=1,
        complaint_count=3,
        payment_count=4,
    )


def test_list_tenants_maps_records_to_rows(monkeypatch):
    service = TenantService()
    fake_repo = _FakeRepo(records=[_sample_record()])

    monkeypatch.setattr(tenant_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(tenant_service_module, "TenantRepository", lambda _s: fake_repo)

    rows = service.list_tenants(
        search="alice",
        status="ACTIVE",
        user_role="front-desk",
        user_office_id=7,
    )

    assert len(rows) == 1
    assert rows[0].id == 7
    assert rows[0].full_name == "Alice Smith"
    assert rows[0].active_lease_count == 1
    assert fake_repo.last_list_kwargs["office_id"] == 7
    assert fake_repo.last_list_kwargs["status"] == "ACTIVE"


def test_get_tenant_returns_detail(monkeypatch):
    service = TenantService()
    fake_repo = _FakeRepo(records=[_sample_record()])

    monkeypatch.setattr(tenant_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(tenant_service_module, "TenantRepository", lambda _s: fake_repo)

    tenant = service.get_tenant(7)

    assert tenant.full_name == "Alice Smith"
    assert tenant.created_by_label == "System Admin (#44)"
    assert tenant.payment_count == 4


def test_get_tenant_raises_when_missing(monkeypatch):
    service = TenantService()
    fake_repo = _FakeRepo()

    monkeypatch.setattr(tenant_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(tenant_service_module, "TenantRepository", lambda _s: fake_repo)

    with pytest.raises(NotFoundError):
        service.get_tenant(999)


def test_create_tenant_persists_profile_with_employee_lookup(monkeypatch):
    service = TenantService()
    fake_repo = _FakeRepo()

    monkeypatch.setattr(tenant_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(tenant_service_module, "TenantRepository", lambda _s: fake_repo)

    tenant_id = service.create_tenant(
        TenantData(
            first_name="Alice",
            last_name="Smith",
            email="ALICE@example.com",
            phone="07123 456789",
            ni_number="AB123456C",
            dob=date(2000, 1, 15),
            occupation="Engineer",
        ),
        user_role="front-desk",
        user_office_id=7,
        creator_account_id=90,
    )

    assert tenant_id == 101
    assert fake_repo.created_tenant_payload == {
        "created_by_employee_id": 31,
        "status": "ACTIVE",
    }
    assert fake_repo.created_profile_payload is not None
    assert fake_repo.created_profile_payload["tenant_id"] == 101
    assert fake_repo.created_profile_payload["email"] == "alice@example.com"
    assert fake_repo.created_profile_payload["occupation"] == "Engineer"


def test_create_tenant_raises_for_duplicate_email(monkeypatch):
    service = TenantService()
    fake_repo = _FakeRepo()
    fake_repo.email_exists_result = True

    monkeypatch.setattr(tenant_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(tenant_service_module, "TenantRepository", lambda _s: fake_repo)

    with pytest.raises(DuplicateError, match="already exists"):
        service.create_tenant(
            TenantData(
                first_name="Alice",
                last_name="Smith",
                email="alice@example.com",
                phone="07123 456789",
                ni_number="AB123456C",
            ),
            user_role="front-desk",
            user_office_id=7,
            creator_account_id=90,
        )


def test_update_tenant_updates_profile_and_status(monkeypatch):
    service = TenantService()
    fake_repo = _FakeRepo(records=[_sample_record(status="ACTIVE")])

    monkeypatch.setattr(tenant_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(tenant_service_module, "TenantRepository", lambda _s: fake_repo)

    service.update_tenant(
        tenant_id=7,
        data=TenantData(
            first_name="Alice",
            last_name="Brown",
            email="alice.brown@example.com",
            phone="07123 456789",
            occupation="Architect",
            status="INACTIVE",
        ),
        user_role="manager",
    )

    assert fake_repo.updated_profile_payload is not None
    assert fake_repo.updated_profile_payload["last_name"] == "Brown"
    assert fake_repo.updated_status_payload == {"tenant_id": 7, "status": "INACTIVE"}


def test_blacklist_tenant_requires_admin_or_manager(monkeypatch):
    service = TenantService()
    fake_repo = _FakeRepo(records=[_sample_record(status="ACTIVE")])

    monkeypatch.setattr(tenant_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(tenant_service_module, "TenantRepository", lambda _s: fake_repo)

    with pytest.raises(OperationNotAllowedError):
        service.blacklist_tenant(7, user_role="front-desk")


def test_reactivate_blacklisted_requires_privileged_role(monkeypatch):
    service = TenantService()
    fake_repo = _FakeRepo(records=[_sample_record(status="BLACKLISTED")])

    monkeypatch.setattr(tenant_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(tenant_service_module, "TenantRepository", lambda _s: fake_repo)

    with pytest.raises(ValidationError, match="blacklisted"):
        service.reactivate_tenant(7, user_role="front-desk", user_office_id=7)
