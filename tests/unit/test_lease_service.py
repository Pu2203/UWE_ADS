from __future__ import annotations

import sys
import types
from datetime import date
from decimal import Decimal

import pytest

_fake_session_manager = types.ModuleType("src.database.session_manager")
_fake_session_manager.get_session = lambda: None
sys.modules.setdefault("src.database.session_manager", _fake_session_manager)

import src.services.lease_service as lease_service_module
from src.core.exceptions import NotFoundError, OperationNotAllowedError, ValidationError
from src.repositories.lease_repository import LeaseRecord
from src.services.lease_service import LeaseData
from src.services.lease_service import LeaseService


class _FakeSession:
	def __enter__(self):
		return self

	def __exit__(self, exc_type, exc, tb):
		return False


class _FakeRepo:
	def __init__(self):
		self.tenant_exists_result = True
		self.apartment_status_result = "AVAILABLE"
		self.active_lease_result = None
		self.get_by_id_result = None
		self.created_payload = None
		self.updated_status_calls = []
		self.updated_apartment_status_calls = []
		self.list_result = []

	def tenant_exists(self, _tenant_id: int) -> bool:
		return self.tenant_exists_result

	def get_apartment_status(self, _apartment_id: int):
		return self.apartment_status_result

	def get_active_lease_for_apartment(self, _apartment_id: int, exclude_lease_id=None):
		return self.active_lease_result

	def create(self, **kwargs):
		self.created_payload = kwargs
		return 101

	def update_apartment_status(self, apartment_id: int, status: str):
		self.updated_apartment_status_calls.append((apartment_id, status))

	def get_by_id(self, _lease_id: int):
		return self.get_by_id_result

	def update_status(self, lease_id: int, status: str):
		self.updated_status_calls.append((lease_id, status))

	def list_leases(self, **_kwargs):
		return self.list_result


def _sample_lease_data() -> LeaseData:
	return LeaseData(
		tenant_id=1,
		apartment_id=11,
		start_date=date(2025, 1, 1),
		end_date=date(2025, 12, 31),
		monthly_rent=Decimal("1200.00"),
		deposit_amount=Decimal("1200.00"),
		minimum_tenancy_months=6,
		bills_included=False,
		lease_status="PENDING",
	)


def test_create_lease_returns_id_when_valid(monkeypatch):
	service = LeaseService()
	fake_repo = _FakeRepo()

	monkeypatch.setattr(lease_service_module, "get_session", lambda: _FakeSession())
	monkeypatch.setattr(lease_service_module, "LeaseRepository", lambda _s: fake_repo)

	lease_id = service.create_lease(_sample_lease_data())

	assert lease_id == 101
	assert fake_repo.created_payload is not None
	assert fake_repo.created_payload["apartment_id"] == 11
	assert fake_repo.updated_apartment_status_calls == []


def test_create_lease_marks_apartment_occupied_when_active(monkeypatch):
	service = LeaseService()
	fake_repo = _FakeRepo()
	payload = _sample_lease_data()
	payload.lease_status = "ACTIVE"

	monkeypatch.setattr(lease_service_module, "get_session", lambda: _FakeSession())
	monkeypatch.setattr(lease_service_module, "LeaseRepository", lambda _s: fake_repo)

	service.create_lease(payload)

	assert fake_repo.updated_apartment_status_calls == [(11, "OCCUPIED")]


def test_create_lease_validates_date_range(monkeypatch):
	service = LeaseService()
	fake_repo = _FakeRepo()
	payload = _sample_lease_data()
	payload.end_date = payload.start_date

	monkeypatch.setattr(lease_service_module, "get_session", lambda: _FakeSession())
	monkeypatch.setattr(lease_service_module, "LeaseRepository", lambda _s: fake_repo)

	with pytest.raises(ValidationError):
		service.create_lease(payload)


def test_create_lease_raises_for_missing_tenant(monkeypatch):
	service = LeaseService()
	fake_repo = _FakeRepo()
	fake_repo.tenant_exists_result = False

	monkeypatch.setattr(lease_service_module, "get_session", lambda: _FakeSession())
	monkeypatch.setattr(lease_service_module, "LeaseRepository", lambda _s: fake_repo)

	with pytest.raises(NotFoundError):
		service.create_lease(_sample_lease_data())


def test_create_lease_raises_for_unavailable_apartment(monkeypatch):
	service = LeaseService()
	fake_repo = _FakeRepo()
	fake_repo.apartment_status_result = "OCCUPIED"

	monkeypatch.setattr(lease_service_module, "get_session", lambda: _FakeSession())
	monkeypatch.setattr(lease_service_module, "LeaseRepository", lambda _s: fake_repo)

	with pytest.raises(OperationNotAllowedError):
		service.create_lease(_sample_lease_data())


def test_activate_lease_sets_status_and_apartment(monkeypatch):
	service = LeaseService()
	fake_repo = _FakeRepo()
	fake_repo.get_by_id_result = LeaseRecord(
		id=7,
		tenant_id=1,
		apartment_id=11,
		start_date=date(2025, 1, 1),
		end_date=date(2025, 12, 31),
		available_from=None,
		monthly_rent=1200.0,
		deposit_amount=1200.0,
		minimum_tenancy_months=6,
		bills_included=False,
		lease_status="PENDING",
	)

	monkeypatch.setattr(lease_service_module, "get_session", lambda: _FakeSession())
	monkeypatch.setattr(lease_service_module, "LeaseRepository", lambda _s: fake_repo)

	service.activate_lease(7)

	assert fake_repo.updated_status_calls == [(7, "ACTIVE")]
	assert fake_repo.updated_apartment_status_calls == [(11, "OCCUPIED")]


def test_end_lease_marks_apartment_available_when_last_active(monkeypatch):
	service = LeaseService()
	fake_repo = _FakeRepo()
	fake_repo.get_by_id_result = LeaseRecord(
		id=9,
		tenant_id=2,
		apartment_id=22,
		start_date=date(2025, 1, 1),
		end_date=date(2025, 12, 31),
		available_from=None,
		monthly_rent=1000.0,
		deposit_amount=1000.0,
		minimum_tenancy_months=6,
		bills_included=False,
		lease_status="ACTIVE",
	)

	monkeypatch.setattr(lease_service_module, "get_session", lambda: _FakeSession())
	monkeypatch.setattr(lease_service_module, "LeaseRepository", lambda _s: fake_repo)

	service.end_lease(9)

	assert fake_repo.updated_status_calls == [(9, "ENDED")]
	assert fake_repo.updated_apartment_status_calls == [(22, "AVAILABLE")]


def test_list_leases_maps_records_to_rows(monkeypatch):
	service = LeaseService()
	fake_repo = _FakeRepo()
	fake_repo.list_result = [
		LeaseRecord(
			id=1,
			tenant_id=3,
			apartment_id=12,
			start_date=date(2025, 1, 1),
			end_date=date(2025, 6, 30),
			available_from=None,
			monthly_rent=950.0,
			deposit_amount=950.0,
			minimum_tenancy_months=6,
			bills_included=True,
			lease_status="ACTIVE",
		)
	]

	monkeypatch.setattr(lease_service_module, "get_session", lambda: _FakeSession())
	monkeypatch.setattr(lease_service_module, "LeaseRepository", lambda _s: fake_repo)

	rows = service.list_leases(lease_status="ACTIVE")

	assert len(rows) == 1
	assert rows[0].id == 1
	assert rows[0].monthly_rent == Decimal("950.0")
	assert rows[0].lease_status == "ACTIVE"
