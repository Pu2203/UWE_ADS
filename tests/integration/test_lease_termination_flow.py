from __future__ import annotations

import sys
import types
from datetime import date
from decimal import Decimal
from types import SimpleNamespace

import pytest

_fake_session_manager = types.ModuleType("src.database.session_manager")
_fake_session_manager.get_session = lambda: None
sys.modules.setdefault("src.database.session_manager", _fake_session_manager)

import src.services.lease_service as lease_service_module
from src.core.exceptions import NotFoundError, OperationNotAllowedError, ValidationError
from src.services.lease_service import LeaseService


class _FakeSession:
    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


class _FakeLeaseRepo:
    def __init__(self):
        self.leases: dict[int, SimpleNamespace] = {
            1: SimpleNamespace(
                id=1,
                tenant_id=10,
                apartment_id=101,
                start_date=date(2026, 1, 1),
                end_date=date(2026, 12, 31),
                available_from=None,
                monthly_rent=1200.00,
                deposit_amount=1200.00,
                minimum_tenancy_months=6,
                bills_included=False,
                lease_status="ACTIVE",
            ),
            2: SimpleNamespace(
                id=2,
                tenant_id=11,
                apartment_id=102,
                start_date=date(2026, 1, 1),
                end_date=date(2026, 12, 31),
                available_from=None,
                monthly_rent=950.00,
                deposit_amount=950.00,
                minimum_tenancy_months=6,
                bills_included=False,
                lease_status="PENDING",
            ),
        }
        self.updated_status = None
        self.updated_apartment_status = None

    def get_by_id(self, lease_id: int):
        return self.leases.get(lease_id)

    def update_status(self, lease_id: int, lease_status: str):
        self.updated_status = (lease_id, lease_status)
        lease = self.leases.get(lease_id)
        if lease is not None:
            lease.lease_status = lease_status

    def get_active_lease_for_apartment(self, apartment_id: int, exclude_lease_id: int | None = None):
        for lease in self.leases.values():
            if exclude_lease_id is not None and lease.id == exclude_lease_id:
                continue
            if lease.apartment_id == apartment_id and lease.lease_status == "ACTIVE":
                return lease
        return None

    def update_apartment_status(self, apartment_id: int, status: str):
        self.updated_apartment_status = (apartment_id, status)


def test_request_early_termination_success(monkeypatch):
    service = LeaseService()
    fake_repo = _FakeLeaseRepo()

    monkeypatch.setattr(lease_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(lease_service_module, "LeaseRepository", lambda _s: fake_repo)

    result = service.request_early_termination(
        lease_id=1,
        notice_date=date(2026, 5, 1),
        termination_date=date(2026, 6, 5),
    )

    assert result.lease_id == 1
    assert result.status == "TERMINATED"
    assert result.penalty_amount == Decimal("60.00")
    assert fake_repo.updated_status == (1, "TERMINATED")
    assert fake_repo.updated_apartment_status == (101, "AVAILABLE")


def test_request_early_termination_rejects_short_notice(monkeypatch):
    service = LeaseService()
    fake_repo = _FakeLeaseRepo()

    monkeypatch.setattr(lease_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(lease_service_module, "LeaseRepository", lambda _s: fake_repo)

    with pytest.raises(OperationNotAllowedError):
        service.request_early_termination(
            lease_id=1,
            notice_date=date(2026, 5, 1),
            termination_date=date(2026, 5, 20),
        )


def test_request_early_termination_rejects_non_active_lease(monkeypatch):
    service = LeaseService()
    fake_repo = _FakeLeaseRepo()

    monkeypatch.setattr(lease_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(lease_service_module, "LeaseRepository", lambda _s: fake_repo)

    with pytest.raises(OperationNotAllowedError):
        service.request_early_termination(
            lease_id=2,
            notice_date=date(2026, 5, 1),
            termination_date=date(2026, 6, 5),
        )


def test_request_early_termination_rejects_missing_lease(monkeypatch):
    service = LeaseService()
    fake_repo = _FakeLeaseRepo()

    monkeypatch.setattr(lease_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(lease_service_module, "LeaseRepository", lambda _s: fake_repo)

    with pytest.raises(NotFoundError):
        service.request_early_termination(
            lease_id=999,
            notice_date=date(2026, 5, 1),
            termination_date=date(2026, 6, 5),
        )


def test_request_early_termination_rejects_bad_dates(monkeypatch):
    service = LeaseService()
    fake_repo = _FakeLeaseRepo()

    monkeypatch.setattr(lease_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(lease_service_module, "LeaseRepository", lambda _s: fake_repo)

    with pytest.raises(ValidationError):
        service.request_early_termination(
            lease_id=1,
            notice_date=date(2026, 6, 5),
            termination_date=date(2026, 6, 5),
        )