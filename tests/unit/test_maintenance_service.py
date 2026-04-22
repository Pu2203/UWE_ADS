from __future__ import annotations

import sys
import types
from datetime import date, datetime, timedelta
from decimal import Decimal
from types import SimpleNamespace

import pytest

_fake_session_manager = types.ModuleType("src.database.session_manager")
_fake_session_manager.get_session = lambda: None
sys.modules.setdefault("src.database.session_manager", _fake_session_manager)

import src.services.maintenance_service as maintenance_service_module
from src.core.exceptions import NotFoundError, OperationNotAllowedError, ValidationError
from src.services.maintenance_service import MaintenanceRequestData
from src.services.maintenance_service import MaintenanceService
from src.services.maintenance_service import ResolveMaintenanceData
from src.services.maintenance_service import ScheduleMaintenanceData


class _FakeSession:
    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


class _FakeRepo:
    def __init__(self):
        self.requests: dict[int, SimpleNamespace] = {
            10: self._request_record(10, "NEW"),
            11: self._request_record(11, "SCHEDULED"),
            12: self._request_record(12, "IN_PROGRESS"),
            13: self._request_record(13, "RESOLVED"),
        }
        self.work_orders: dict[int, SimpleNamespace] = {
            100: SimpleNamespace(
                id=100,
                maintenance_request_id=11,
                assigned_to_employee_id=7,
                scheduled_start=datetime.now(),
                scheduled_end=datetime.now() + timedelta(hours=2),
                status="ASSIGNED",
            ),
            101: SimpleNamespace(
                id=101,
                maintenance_request_id=12,
                assigned_to_employee_id=7,
                scheduled_start=datetime.now(),
                scheduled_end=datetime.now() + timedelta(hours=2),
                status="IN_PROGRESS",
            ),
        }
        self.created_request_payload = None
        self.created_work_order_payload = None
        self.updated_request_status = None
        self.updated_request_schedule = None
        self.updated_resolution_payload = None
        self.updated_work_order_status = None
        self.work_log_payload = None
        self.has_open_work_orders_result = False
        self.account_employee_lookup: dict[int, int] = {1: 7}

    @staticmethod
    def _request_record(request_id: int, status: str) -> SimpleNamespace:
        return SimpleNamespace(
            id=request_id,
            apartment_id=1,
            apartment_label="A-101 - Main Building (#1)",
            tenant_id=None,
            reported_by_employee_id=None,
            description="Leaking pipe",
            priority="MEDIUM",
            request_status=status,
            date_reported=date.today(),
            scheduled_date=None,
            resolved_date=None,
            resolved_cost=None,
            time_taken_hours=None,
        )

    def apartment_exists(self, _apartment_id: int, office_id=None) -> bool:
        return True

    def tenant_exists(self, _tenant_id: int) -> bool:
        return True

    def employee_exists(self, _employee_id: int, office_id=None) -> bool:
        return True

    def get_employee_id_by_account(self, account_id: int, office_id=None):
        _ = office_id
        return self.account_employee_lookup.get(account_id)

    def create_request(self, **kwargs):
        self.created_request_payload = kwargs
        return 99

    def get_request_by_id(self, request_id: int, office_id=None):
        return self.requests.get(request_id)

    def update_request_schedule(self, **kwargs):
        self.updated_request_schedule = kwargs
        request = self.requests.get(kwargs["request_id"])
        if request is not None:
            request.request_status = kwargs["request_status"]
            request.scheduled_date = kwargs["scheduled_date"]

    def create_work_order(self, **kwargs):
        self.created_work_order_payload = kwargs
        return 555

    def get_work_order_by_id(self, work_order_id: int, office_id=None):
        return self.work_orders.get(work_order_id)

    def update_request_status(self, request_id: int, request_status: str):
        self.updated_request_status = (request_id, request_status)
        request = self.requests.get(request_id)
        if request is not None:
            request.request_status = request_status

    def update_work_order_status(self, work_order_id: int, status: str):
        self.updated_work_order_status = (work_order_id, status)
        work_order = self.work_orders.get(work_order_id)
        if work_order is not None:
            work_order.status = status

    def has_open_work_orders(self, _request_id: int) -> bool:
        return self.has_open_work_orders_result

    def update_request_resolution(self, **kwargs):
        self.updated_resolution_payload = kwargs
        request = self.requests.get(kwargs["request_id"])
        if request is not None:
            request.request_status = kwargs["request_status"]

    def add_work_log(self, **kwargs):
        self.work_log_payload = kwargs
        return 888

    def list_requests(self, **_kwargs):
        return list(self.requests.values())

    def list_work_orders_for_request(self, request_id: int, office_id=None):
        return [
            item
            for item in self.work_orders.values()
            if int(item.maintenance_request_id) == int(request_id)
        ]

    def list_apartment_options(self, office_id=None):
        return [SimpleNamespace(id=1, label="A-101")]

    def list_tenant_options(self, office_id=None):
        return [SimpleNamespace(id=1, label="Tenant 1")]

    def list_maintenance_staff_options(self, office_id=None):
        return [SimpleNamespace(id=7, label="Tech 7")]


def test_create_request_rejects_empty_description(monkeypatch):
    service = MaintenanceService()
    fake_repo = _FakeRepo()

    monkeypatch.setattr(maintenance_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(maintenance_service_module, "MaintenanceRepository", lambda _s: fake_repo)

    with pytest.raises(ValidationError):
        service.create_request(
            MaintenanceRequestData(
                apartment_id=1,
                tenant_id=None,
                reported_by_employee_id=None,
                description="   ",
                priority="MEDIUM",
                date_reported=date.today(),
            )
        )


def test_schedule_request_creates_work_order_and_updates_status(monkeypatch):
    service = MaintenanceService()
    fake_repo = _FakeRepo()

    monkeypatch.setattr(maintenance_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(maintenance_service_module, "MaintenanceRepository", lambda _s: fake_repo)

    work_order_id = service.schedule_request(
        ScheduleMaintenanceData(
            request_id=10,
            assigned_to_employee_id=7,
            scheduled_start=datetime.now() + timedelta(hours=1),
            scheduled_end=datetime.now() + timedelta(hours=3),
        )
    )

    assert work_order_id == 555
    assert fake_repo.updated_request_schedule is not None
    assert fake_repo.updated_request_schedule["request_status"] == "SCHEDULED"
    assert fake_repo.created_work_order_payload is not None


def test_create_request_defaults_reporter_to_current_account_employee(monkeypatch):
    service = MaintenanceService()
    fake_repo = _FakeRepo()
    monkeypatch.setattr(maintenance_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(maintenance_service_module, "MaintenanceRepository", lambda _s: fake_repo)

    service.create_request(
        MaintenanceRequestData(
            apartment_id=1,
            tenant_id=None,
            reported_by_employee_id=None,
            description="Window lock broken",
            priority="LOW",
            date_reported=date.today(),
        ),
        reporter_account_id=1,
    )

    assert fake_repo.created_request_payload is not None
    assert fake_repo.created_request_payload["reported_by_employee_id"] == 7


def test_create_request_raises_when_current_account_has_no_employee(monkeypatch):
    service = MaintenanceService()
    fake_repo = _FakeRepo()
    fake_repo.account_employee_lookup.clear()
    monkeypatch.setattr(maintenance_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(maintenance_service_module, "MaintenanceRepository", lambda _s: fake_repo)

    with pytest.raises(NotFoundError):
        service.create_request(
            MaintenanceRequestData(
                apartment_id=1,
                tenant_id=None,
                reported_by_employee_id=None,
                description="Boiler issue",
                priority="HIGH",
                date_reported=date.today(),
            ),
            reporter_account_id=999,
        )


def test_start_work_order_updates_request_and_work_order(monkeypatch):
    service = MaintenanceService()
    fake_repo = _FakeRepo()

    monkeypatch.setattr(maintenance_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(maintenance_service_module, "MaintenanceRepository", lambda _s: fake_repo)

    service.start_work_order(100)

    assert fake_repo.updated_work_order_status == (100, "IN_PROGRESS")
    assert fake_repo.updated_request_status == (11, "IN_PROGRESS")


def test_complete_work_order_rejects_done_status(monkeypatch):
    service = MaintenanceService()
    fake_repo = _FakeRepo()
    fake_repo.work_orders[102] = SimpleNamespace(
        id=102,
        maintenance_request_id=12,
        assigned_to_employee_id=7,
        scheduled_start=datetime.now(),
        scheduled_end=datetime.now() + timedelta(hours=1),
        status="DONE",
    )

    monkeypatch.setattr(maintenance_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(maintenance_service_module, "MaintenanceRepository", lambda _s: fake_repo)

    with pytest.raises(OperationNotAllowedError):
        service.complete_work_order(102)


def test_resolve_request_requires_no_open_work_orders(monkeypatch):
    service = MaintenanceService()
    fake_repo = _FakeRepo()
    fake_repo.has_open_work_orders_result = True

    monkeypatch.setattr(maintenance_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(maintenance_service_module, "MaintenanceRepository", lambda _s: fake_repo)

    with pytest.raises(OperationNotAllowedError):
        service.resolve_request(
            ResolveMaintenanceData(
                request_id=12,
                resolved_cost=Decimal("50.00"),
                time_taken_hours=Decimal("2.50"),
            )
        )


def test_close_request_requires_resolved(monkeypatch):
    service = MaintenanceService()
    fake_repo = _FakeRepo()

    monkeypatch.setattr(maintenance_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(maintenance_service_module, "MaintenanceRepository", lambda _s: fake_repo)

    with pytest.raises(OperationNotAllowedError):
        service.close_request(10)


def test_add_work_log_for_minutes_validates_positive_minutes(monkeypatch):
    service = MaintenanceService()
    fake_repo = _FakeRepo()

    monkeypatch.setattr(maintenance_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(maintenance_service_module, "MaintenanceRepository", lambda _s: fake_repo)

    with pytest.raises(ValidationError):
        service.add_work_log_for_minutes(work_order_id=101, minutes=0)


def test_add_work_log_for_minutes_in_progress_succeeds(monkeypatch):
    service = MaintenanceService()
    fake_repo = _FakeRepo()

    monkeypatch.setattr(maintenance_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(maintenance_service_module, "MaintenanceRepository", lambda _s: fake_repo)

    log_id = service.add_work_log_for_minutes(work_order_id=101, minutes=25, notes="Replaced valve")

    assert log_id == 888
    assert fake_repo.work_log_payload is not None
    assert fake_repo.work_log_payload["minutes_spent"] == 25
