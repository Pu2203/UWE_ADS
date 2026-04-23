from __future__ import annotations

import sys
import types
from datetime import date, timedelta
from decimal import Decimal

import pytest

_fake_session_manager = types.ModuleType("src.database.session_manager")
_fake_session_manager.get_session = lambda: None
sys.modules.setdefault("src.database.session_manager", _fake_session_manager)

import src.services.lease_service as lease_service_module
from src.core.exceptions import NotFoundError, OperationNotAllowedError, ValidationError
from src.repositories.lease_repository import LeaseChangeRequestRecord
from src.repositories.lease_repository import LeaseRecord
from src.repositories.lease_repository import LeaseTenantRecord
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
		self.apartment_monthly_rent_result = 1450.0
		self.apartment_max_tenants_result = 3
		self.active_lease_tenant_ids: set[int] = set()
		self.active_lease_result = None
		self.active_lease_count_result = 0
		self.get_by_id_result = None
		self.created_payload = None
		self.created_change_requests = []
		self.updated_status_calls = []
		self.updated_apartment_status_calls = []
		self.primary_tenant_updates = []
		self.available_from_updates = []
		self.list_result = []
		self.lease_tenants: list[LeaseTenantRecord] = []
		self.lease_has_tenant_result = False
		self.next_assignment_id = 500
		self.change_requests: list[LeaseChangeRequestRecord] = []

	def tenant_exists(self, _tenant_id: int) -> bool:
		return self.tenant_exists_result

	def get_apartment_status(self, _apartment_id: int):
		return self.apartment_status_result

	def get_active_lease_for_apartment(self, _apartment_id: int, exclude_lease_id=None):
		_ = exclude_lease_id
		return self.active_lease_result

	def get_apartment_monthly_rent(self, _apartment_id: int):
		return self.apartment_monthly_rent_result

	def get_apartment_max_tenants(self, _apartment_id: int):
		return self.apartment_max_tenants_result

	def tenant_has_active_lease(self, tenant_id: int, exclude_lease_id=None):
		_ = exclude_lease_id
		return tenant_id in self.active_lease_tenant_ids

	def create(self, **kwargs):
		self.created_payload = kwargs
		return 101

	def add_lease_tenant(self, lease_id: int, tenant_id: int, is_lead_tenant=False, rent_share=None):
		self.next_assignment_id += 1
		record = LeaseTenantRecord(
			id=self.next_assignment_id,
			lease_id=lease_id,
			tenant_id=tenant_id,
			is_lead_tenant=bool(is_lead_tenant),
			rent_share=rent_share,
		)
		self.lease_tenants.append(record)
		return self.next_assignment_id

	def list_lease_tenants(self, lease_id: int):
		return [item for item in self.lease_tenants if item.lease_id == lease_id]

	def get_lease_tenant_count(self, lease_id: int):
		return len([item for item in self.lease_tenants if item.lease_id == lease_id])

	def lease_has_tenant(self, lease_id: int, tenant_id: int) -> bool:
		if self.lease_has_tenant_result:
			return True
		return any(item.lease_id == lease_id and item.tenant_id == tenant_id for item in self.lease_tenants)

	def set_lead_tenant(self, lease_id: int, tenant_id: int):
		updated: list[LeaseTenantRecord] = []
		for item in self.lease_tenants:
			if item.lease_id != lease_id:
				updated.append(item)
				continue
			updated.append(
				LeaseTenantRecord(
					id=item.id,
					lease_id=item.lease_id,
					tenant_id=item.tenant_id,
					is_lead_tenant=item.tenant_id == tenant_id,
					rent_share=item.rent_share,
				)
			)
		self.lease_tenants = updated

	def update_tenant_rent_share(self, lease_id: int, tenant_id: int, rent_share: float | None):
		updated: list[LeaseTenantRecord] = []
		for item in self.lease_tenants:
			if item.lease_id == lease_id and item.tenant_id == tenant_id:
				updated.append(
					LeaseTenantRecord(
						id=item.id,
						lease_id=item.lease_id,
						tenant_id=item.tenant_id,
						is_lead_tenant=item.is_lead_tenant,
						rent_share=rent_share,
					)
				)
			else:
				updated.append(item)
		self.lease_tenants = updated

	def remove_lease_tenant(self, lease_id: int, tenant_id: int):
		self.lease_tenants = [
			item for item in self.lease_tenants if not (item.lease_id == lease_id and item.tenant_id == tenant_id)
		]

	def create_change_request(
		self,
		lease_id: int,
		tenant_id: int,
		request_type: str,
		request_status: str = "REQUESTED",
		proposed_move_out_date: date | None = None,
		notes: str | None = None,
	):
		request_id = len(self.change_requests) + 1
		record = LeaseChangeRequestRecord(
			id=request_id,
			lease_id=lease_id,
			tenant_id=tenant_id,
			request_type=request_type,
			request_status=request_status,
			proposed_move_out_date=proposed_move_out_date,
			approved_by_employee_id=None,
			notes=notes,
		)
		self.change_requests.append(record)
		self.created_change_requests.append(record)
		return request_id

	def list_change_requests(self, lease_id: int, request_type: str | None = None, request_status: str | None = None):
		rows = [item for item in self.change_requests if item.lease_id == lease_id]
		if request_type is not None:
			rows = [item for item in rows if item.request_type == request_type]
		if request_status is not None:
			rows = [item for item in rows if item.request_status == request_status]
		return rows

	def update_change_request_status(
		self,
		request_id: int,
		request_status: str,
		approved_by_employee_id: int | None = None,
		notes: str | None = None,
	):
		updated: list[LeaseChangeRequestRecord] = []
		for item in self.change_requests:
			if item.id != request_id:
				updated.append(item)
				continue
			updated.append(
				LeaseChangeRequestRecord(
					id=item.id,
					lease_id=item.lease_id,
					tenant_id=item.tenant_id,
					request_type=item.request_type,
					request_status=request_status,
					proposed_move_out_date=item.proposed_move_out_date,
					approved_by_employee_id=approved_by_employee_id,
					notes=notes or item.notes,
				)
			)
		self.change_requests = updated

	def update_apartment_status(self, apartment_id: int, status: str):
		self.updated_apartment_status_calls.append((apartment_id, status))
		self.apartment_status_result = status

	def get_by_id(self, _lease_id: int):
		return self.get_by_id_result

	def update_status(self, lease_id: int, status: str):
		self.updated_status_calls.append((lease_id, status))

	def update_primary_tenant(self, lease_id: int, tenant_id: int):
		self.primary_tenant_updates.append((lease_id, tenant_id))
		if self.get_by_id_result is not None and int(self.get_by_id_result.id) == int(lease_id):
			self.get_by_id_result = LeaseRecord(
				id=self.get_by_id_result.id,
				tenant_id=int(tenant_id),
				apartment_id=self.get_by_id_result.apartment_id,
				start_date=self.get_by_id_result.start_date,
				end_date=self.get_by_id_result.end_date,
				available_from=self.get_by_id_result.available_from,
				monthly_rent=self.get_by_id_result.monthly_rent,
				deposit_amount=self.get_by_id_result.deposit_amount,
				bills_included=self.get_by_id_result.bills_included,
				lease_status=self.get_by_id_result.lease_status,
			)

	def set_available_from(self, lease_id: int, available_from: date | None):
		self.available_from_updates.append((lease_id, available_from))

	def count_active_leases(self, _apartment_id: int, exclude_lease_id=None):
		_ = exclude_lease_id
		return self.active_lease_count_result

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
		bills_included=False,
		lease_status="PENDING",
	)


def _sample_active_lease() -> LeaseRecord:
	return LeaseRecord(
		id=10,
		tenant_id=1,
		apartment_id=11,
		start_date=date(2025, 1, 1),
		end_date=date(2025, 12, 31),
		available_from=None,
		monthly_rent=1500.0,
		deposit_amount=1000.0,
		bills_included=True,
		lease_status="ACTIVE",
	)


def _wire(monkeypatch, fake_repo: _FakeRepo):
	monkeypatch.setattr(lease_service_module, "get_session", lambda: _FakeSession())
	monkeypatch.setattr(lease_service_module, "LeaseRepository", lambda _s: fake_repo)


def test_create_lease_creates_lead_tenant_assignment(monkeypatch):
	service = LeaseService()
	fake_repo = _FakeRepo()
	_wire(monkeypatch, fake_repo)

	lease_id = service.create_lease(_sample_lease_data())

	assert lease_id == 101
	assert fake_repo.created_payload is not None
	assert fake_repo.created_payload["monthly_rent"] == 1450.0
	assert fake_repo.get_lease_tenant_count(101) == 1
	assert fake_repo.list_lease_tenants(101)[0].is_lead_tenant is True


def test_create_lease_rejects_second_active_lease_for_same_flat(monkeypatch):
	service = LeaseService()
	fake_repo = _FakeRepo()
	payload = _sample_lease_data()
	payload.lease_status = "ACTIVE"
	fake_repo.active_lease_result = _sample_active_lease()
	_wire(monkeypatch, fake_repo)

	with pytest.raises(OperationNotAllowedError):
		service.create_lease(payload)


def test_create_lease_rejects_when_tenant_has_another_active_lease(monkeypatch):
	service = LeaseService()
	fake_repo = _FakeRepo()
	payload = _sample_lease_data()
	payload.lease_status = "ACTIVE"
	fake_repo.active_lease_tenant_ids = {1}
	_wire(monkeypatch, fake_repo)

	with pytest.raises(OperationNotAllowedError):
		service.create_lease(payload)


def test_create_lease_rejects_pending_when_tenant_has_another_active_lease(monkeypatch):
	service = LeaseService()
	fake_repo = _FakeRepo()
	payload = _sample_lease_data()
	payload.lease_status = "PENDING"
	fake_repo.active_lease_tenant_ids = {1}
	_wire(monkeypatch, fake_repo)

	with pytest.raises(OperationNotAllowedError):
		service.create_lease(payload)


def test_activate_lease_rejects_when_other_active_exists(monkeypatch):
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
		bills_included=False,
		lease_status="PENDING",
	)
	fake_repo.active_lease_result = _sample_active_lease()
	_wire(monkeypatch, fake_repo)

	with pytest.raises(OperationNotAllowedError):
		service.activate_lease(7)


def test_activate_lease_sets_apartment_occupied(monkeypatch):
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
		bills_included=False,
		lease_status="PENDING",
	)
	_wire(monkeypatch, fake_repo)

	service.activate_lease(7)

	assert fake_repo.updated_status_calls == [(7, "ACTIVE")]
	assert fake_repo.updated_apartment_status_calls == [(11, "OCCUPIED")]


def test_activate_lease_rejects_when_tenant_has_other_active_lease(monkeypatch):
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
		bills_included=False,
		lease_status="PENDING",
	)
	fake_repo.active_lease_tenant_ids = {1}
	_wire(monkeypatch, fake_repo)

	with pytest.raises(OperationNotAllowedError):
		service.activate_lease(7)


def test_end_lease_future_move_out_keeps_apartment_occupied(monkeypatch):
	service = LeaseService()
	fake_repo = _FakeRepo()
	fake_repo.apartment_status_result = "OCCUPIED"
	fake_repo.get_by_id_result = _sample_active_lease()
	_wire(monkeypatch, fake_repo)

	service.end_lease(lease_id=10, terminated=True, move_out_date=date.today() + timedelta(days=7))

	assert fake_repo.updated_status_calls == [(10, "TERMINATED")]
	assert fake_repo.available_from_updates[-1][0] == 10
	assert ("AVAILABLE" not in [status for _, status in fake_repo.updated_apartment_status_calls])


def test_add_tenant_to_lease_adds_joint_tenant(monkeypatch):
	service = LeaseService()
	fake_repo = _FakeRepo()
	fake_repo.get_by_id_result = _sample_active_lease()
	fake_repo.lease_tenants = [
		LeaseTenantRecord(id=1, lease_id=10, tenant_id=1, is_lead_tenant=True, rent_share=None)
	]
	_wire(monkeypatch, fake_repo)

	assignment_id = service.add_tenant_to_lease(lease_id=10, tenant_id=2, rent_share=Decimal("700.00"))

	assert assignment_id > 0
	assert fake_repo.get_lease_tenant_count(10) == 2
	assert any(item.tenant_id == 2 for item in fake_repo.list_lease_tenants(10))


def test_add_tenant_to_lease_rejects_when_flat_capacity_reached(monkeypatch):
	service = LeaseService()
	fake_repo = _FakeRepo()
	fake_repo.apartment_max_tenants_result = 2
	fake_repo.get_by_id_result = _sample_active_lease()
	fake_repo.lease_tenants = [
		LeaseTenantRecord(id=1, lease_id=10, tenant_id=1, is_lead_tenant=True, rent_share=None),
		LeaseTenantRecord(id=2, lease_id=10, tenant_id=3, is_lead_tenant=False, rent_share=None),
	]
	_wire(monkeypatch, fake_repo)

	with pytest.raises(OperationNotAllowedError):
		service.add_tenant_to_lease(lease_id=10, tenant_id=4)


def test_add_tenant_to_active_lease_rejects_when_tenant_has_other_active_lease(monkeypatch):
	service = LeaseService()
	fake_repo = _FakeRepo()
	fake_repo.get_by_id_result = _sample_active_lease()
	fake_repo.lease_tenants = [
		LeaseTenantRecord(id=1, lease_id=10, tenant_id=1, is_lead_tenant=True, rent_share=None)
	]
	fake_repo.active_lease_tenant_ids = {2}
	_wire(monkeypatch, fake_repo)

	with pytest.raises(OperationNotAllowedError):
		service.add_tenant_to_lease(lease_id=10, tenant_id=2)


def test_submit_whole_tenancy_termination_requires_all_joint_tenants(monkeypatch):
	service = LeaseService()
	fake_repo = _FakeRepo()
	fake_repo.get_by_id_result = _sample_active_lease()
	fake_repo.lease_tenants = [
		LeaseTenantRecord(id=1, lease_id=10, tenant_id=1, is_lead_tenant=True, rent_share=None),
		LeaseTenantRecord(id=2, lease_id=10, tenant_id=2, is_lead_tenant=False, rent_share=None),
	]
	_wire(monkeypatch, fake_repo)

	with pytest.raises(ValidationError):
		service.submit_whole_tenancy_termination_request(lease_id=10, requesting_tenant_ids=[1])


def test_approve_whole_tenancy_termination_returns_penalty(monkeypatch):
	service = LeaseService()
	fake_repo = _FakeRepo()
	fake_repo.apartment_status_result = "OCCUPIED"
	fake_repo.get_by_id_result = _sample_active_lease()
	fake_repo.lease_tenants = [
		LeaseTenantRecord(id=1, lease_id=10, tenant_id=1, is_lead_tenant=True, rent_share=None),
		LeaseTenantRecord(id=2, lease_id=10, tenant_id=2, is_lead_tenant=False, rent_share=None),
	]
	fake_repo.change_requests = [
		LeaseChangeRequestRecord(
			id=1,
			lease_id=10,
			tenant_id=1,
			request_type=LeaseService.WHOLE_TERMINATION,
			request_status=LeaseService.REQUESTED,
			proposed_move_out_date=None,
			approved_by_employee_id=None,
			notes=None,
		),
		LeaseChangeRequestRecord(
			id=2,
			lease_id=10,
			tenant_id=2,
			request_type=LeaseService.WHOLE_TERMINATION,
			request_status=LeaseService.REQUESTED,
			proposed_move_out_date=None,
			approved_by_employee_id=None,
			notes=None,
		),
	]
	_wire(monkeypatch, fake_repo)

	penalty = service.approve_whole_tenancy_termination(lease_id=10, approved_by_employee_id=99)

	assert penalty == Decimal("75.000")
	assert fake_repo.updated_status_calls[-1] == (10, "TERMINATED")


def test_submit_tenant_withdrawal_creates_replacement_required_request(monkeypatch):
	service = LeaseService()
	fake_repo = _FakeRepo()
	fake_repo.get_by_id_result = _sample_active_lease()
	fake_repo.lease_tenants = [
		LeaseTenantRecord(id=1, lease_id=10, tenant_id=1, is_lead_tenant=True, rent_share=None),
		LeaseTenantRecord(id=2, lease_id=10, tenant_id=2, is_lead_tenant=False, rent_share=None),
	]
	_wire(monkeypatch, fake_repo)

	request_id = service.submit_tenant_withdrawal_request(lease_id=10, tenant_id=2)

	assert request_id == 1
	assert fake_repo.created_change_requests[0].request_type == LeaseService.TENANT_WITHDRAWAL_REPLACEMENT_REQUIRED


def test_submit_tenant_withdrawal_rejects_duplicate_pending_request(monkeypatch):
	service = LeaseService()
	fake_repo = _FakeRepo()
	fake_repo.get_by_id_result = _sample_active_lease()
	fake_repo.lease_tenants = [
		LeaseTenantRecord(id=1, lease_id=10, tenant_id=1, is_lead_tenant=True, rent_share=None),
		LeaseTenantRecord(id=2, lease_id=10, tenant_id=2, is_lead_tenant=False, rent_share=None),
	]
	fake_repo.change_requests = [
		LeaseChangeRequestRecord(
			id=1,
			lease_id=10,
			tenant_id=2,
			request_type=LeaseService.TENANT_WITHDRAWAL_REPLACEMENT_REQUIRED,
			request_status=LeaseService.REQUESTED,
			proposed_move_out_date=None,
			approved_by_employee_id=None,
			notes=None,
		)
	]
	_wire(monkeypatch, fake_repo)

	with pytest.raises(OperationNotAllowedError):
		service.submit_tenant_withdrawal_request(lease_id=10, tenant_id=2)


def test_terminate_tenant_from_joint_lease_removes_membership(monkeypatch):
	service = LeaseService()
	fake_repo = _FakeRepo()
	fake_repo.get_by_id_result = _sample_active_lease()
	fake_repo.lease_tenants = [
		LeaseTenantRecord(id=1, lease_id=10, tenant_id=1, is_lead_tenant=True, rent_share=None),
		LeaseTenantRecord(id=2, lease_id=10, tenant_id=2, is_lead_tenant=False, rent_share=None),
	]
	_wire(monkeypatch, fake_repo)

	service.terminate_tenant_from_joint_lease(lease_id=10, tenant_id=2)

	tenant_ids = {item.tenant_id for item in fake_repo.list_lease_tenants(10)}
	assert tenant_ids == {1}
	assert fake_repo.primary_tenant_updates[-1] == (10, 1)


def test_terminate_tenant_from_joint_lease_updates_primary_when_lead_leaves(monkeypatch):
	service = LeaseService()
	fake_repo = _FakeRepo()
	fake_repo.get_by_id_result = _sample_active_lease()
	fake_repo.lease_tenants = [
		LeaseTenantRecord(id=1, lease_id=10, tenant_id=1, is_lead_tenant=True, rent_share=None),
		LeaseTenantRecord(id=2, lease_id=10, tenant_id=2, is_lead_tenant=False, rent_share=None),
	]
	_wire(monkeypatch, fake_repo)

	service.terminate_tenant_from_joint_lease(lease_id=10, tenant_id=1)

	tenants = fake_repo.list_lease_tenants(10)
	assert len(tenants) == 1
	assert tenants[0].tenant_id == 2
	assert tenants[0].is_lead_tenant is True
	assert fake_repo.primary_tenant_updates[-1] == (10, 2)


def test_replace_withdrawn_tenant_swaps_membership(monkeypatch):
	service = LeaseService()
	fake_repo = _FakeRepo()
	fake_repo.get_by_id_result = _sample_active_lease()
	fake_repo.lease_tenants = [
		LeaseTenantRecord(id=1, lease_id=10, tenant_id=1, is_lead_tenant=True, rent_share=None),
		LeaseTenantRecord(id=2, lease_id=10, tenant_id=2, is_lead_tenant=False, rent_share=None),
	]
	fake_repo.change_requests = [
		LeaseChangeRequestRecord(
			id=1,
			lease_id=10,
			tenant_id=2,
			request_type=LeaseService.TENANT_WITHDRAWAL_REPLACEMENT_REQUIRED,
			request_status=LeaseService.REQUESTED,
			proposed_move_out_date=None,
			approved_by_employee_id=None,
			notes=None,
		)
	]
	_wire(monkeypatch, fake_repo)

	new_assignment_id = service.replace_withdrawn_tenant(lease_id=10, leaving_tenant_id=2, new_tenant_id=3)

	assert new_assignment_id > 0
	tenant_ids = {item.tenant_id for item in fake_repo.list_lease_tenants(10)}
	assert tenant_ids == {1, 3}


def test_replace_withdrawn_tenant_rejects_if_new_tenant_has_other_active_lease(monkeypatch):
	service = LeaseService()
	fake_repo = _FakeRepo()
	fake_repo.get_by_id_result = _sample_active_lease()
	fake_repo.lease_tenants = [
		LeaseTenantRecord(id=1, lease_id=10, tenant_id=1, is_lead_tenant=True, rent_share=None),
		LeaseTenantRecord(id=2, lease_id=10, tenant_id=2, is_lead_tenant=False, rent_share=None),
	]
	fake_repo.active_lease_tenant_ids = {3}
	_wire(monkeypatch, fake_repo)

	with pytest.raises(OperationNotAllowedError):
		service.replace_withdrawn_tenant(lease_id=10, leaving_tenant_id=2, new_tenant_id=3)


def test_end_tenancy_after_withdrawal_review_terminates_whole_lease(monkeypatch):
	service = LeaseService()
	fake_repo = _FakeRepo()
	fake_repo.apartment_status_result = "OCCUPIED"
	fake_repo.get_by_id_result = _sample_active_lease()
	fake_repo.change_requests = [
		LeaseChangeRequestRecord(
			id=1,
			lease_id=10,
			tenant_id=2,
			request_type=LeaseService.TENANT_WITHDRAWAL_REPLACEMENT_REQUIRED,
			request_status=LeaseService.REQUESTED,
			proposed_move_out_date=None,
			approved_by_employee_id=None,
			notes=None,
		)
	]
	_wire(monkeypatch, fake_repo)

	penalty = service.end_tenancy_after_withdrawal_review(lease_id=10, approved_by_employee_id=99)

	assert penalty == Decimal("75.000")
	assert fake_repo.updated_status_calls[-1] == (10, "TERMINATED")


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
			bills_included=True,
			lease_status="ACTIVE",
		)
	]
	_wire(monkeypatch, fake_repo)

	rows = service.list_leases(lease_status="ACTIVE")

	assert len(rows) == 1
	assert rows[0].id == 1
	assert rows[0].monthly_rent == Decimal("950.0")
	assert rows[0].lease_status == "ACTIVE"
