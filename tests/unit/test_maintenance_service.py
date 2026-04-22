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
from src.core.exceptions import OperationNotAllowedError, ValidationError
from src.services.maintenance_service import (
    MaintenanceRequestData,
    MaintenanceService,
    ResolveMaintenanceData,
    ScheduleMaintenanceData,
)


class _FakeSession:
    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


class _FakeRepo:
    def __init__(self):
        self.requests = {
            10: self._request_record(10, "NEW"),
            11: self._request_record(11, "SCHEDULED"),
            12: self._request_record(12, "IN_PROGRESS"),
            13: self._request_record(13, "RESOLVED"),
        }

        self.work_orders = {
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
        self.employee_has_schedule_conflict_result = False

    @staticmethod
    def _request_record(request_id: int, status: str):
        return SimpleNamespace(
            id=request_id,
            apartment_id=1,
            apartment_label="A-101",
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

    def apartment_exists(self, _):
        return True

    def tenant_exists(self, _):
        return True

    def employee_exists(self, _, office_id=None):
        return True

    def employee_has_schedule_conflict(self, *_, **__):
        return self.employee_has_schedule_conflict_result

    def create_request(self, **kwargs):
        self.created_request_payload = kwargs
        return 99

    def get_request_by_id(self, request_id: int, office_id=None):
        return self.requests.get(request_id)

    def update_request_schedule(self, **kwargs):
        self.updated_request_schedule = kwargs
        req = self.requests.get(kwargs["request_id"])
        if req:
            req.request_status = kwargs["request_status"]

    def create_work_order(self, **kwargs):
        self.created_work_order_payload = kwargs
        return 555

    def get_work_order_by_id(self, work_order_id: int, office_id=None):
        return self.work_orders.get(work_order_id)

    def update_request_status(self, request_id, status):
        self.updated_request_status = (request_id, status)

    def update_work_order_status(self, work_order_id, status):
        self.updated_work_order_status = (work_order_id, status)

    def has_open_work_orders(self, _):
        return self.has_open_work_orders_result

    def update_request_resolution(self, **kwargs):
        self.updated_resolution_payload = kwargs

    def add_work_log(self, **kwargs):
        self.work_log_payload = kwargs
        return 888

    def list_requests(self, **_):
        return list(self.requests.values())

    def list_work_orders_for_request(self, request_id):
        return [
            w for w in self.work_orders.values()
            if w.maintenance_request_id == request_id
        ]

    def list_apartment_options(self, **_):
        return [SimpleNamespace(id=1, label="A-101")]

    def list_tenant_options(self, **_):
        return [SimpleNamespace(id=1, label="Tenant 1")]

    def list_maintenance_staff_options(self, **_):
        return [SimpleNamespace(id=7, label="Tech 7")]


def _setup(monkeypatch, repo):
    monkeypatch.setattr(maintenance_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(maintenance_service_module, "MaintenanceRepository", lambda _: repo)


def test_create_request_rejects_empty_description(monkeypatch):
    service = MaintenanceService()
    repo = _FakeRepo()
    _setup(monkeypatch, repo)

    with pytest.raises(ValidationError):
        service.create_request(
            MaintenanceRequestData(
                apartment_id=1,
                tenant_id=None,
                reported_by_employee_id=None,
                description=" ",
                priority="MEDIUM",
                date_reported=date.today(),
            )
        )


def test_schedule_request_success(monkeypatch):
    service = MaintenanceService()
    repo = _FakeRepo()
    _setup(monkeypatch, repo)

    wid = service.schedule_request(
        ScheduleMaintenanceData(
            request_id=10,
            assigned_to_employee_id=7,
            scheduled_start=datetime.now(),
            scheduled_end=datetime.now() + timedelta(hours=1),
        )
    )

    assert wid == 555


def test_schedule_conflict(monkeypatch):
    service = MaintenanceService()
    repo = _FakeRepo()
    repo.employee_has_schedule_conflict_result = True
    _setup(monkeypatch, repo)

    with pytest.raises(OperationNotAllowedError):
        service.schedule_request(
            ScheduleMaintenanceData(
                request_id=10,
                assigned_to_employee_id=7,
                scheduled_start=datetime.now(),
                scheduled_end=datetime.now() + timedelta(hours=1),
            )
        )


def test_start_work(monkeypatch):
    service = MaintenanceService()
    repo = _FakeRepo()
    _setup(monkeypatch, repo)

    service.start_work_order(100)

    assert repo.updated_work_order_status == (100, "IN_PROGRESS")


def test_complete_reject_done(monkeypatch):
    service = MaintenanceService()
    repo = _FakeRepo()
    repo.work_orders[102] = SimpleNamespace(id=102, maintenance_request_id=10, status="DONE")
    _setup(monkeypatch, repo)

    with pytest.raises(OperationNotAllowedError):
        service.complete_work_order(102)


def test_resolve_requires_no_open(monkeypatch):
    service = MaintenanceService()
    repo = _FakeRepo()
    repo.has_open_work_orders_result = True
    _setup(monkeypatch, repo)

    with pytest.raises(OperationNotAllowedError):
        service.resolve_request(
            ResolveMaintenanceData(
                request_id=10,
                resolved_cost=Decimal("10"),
                time_taken_hours=Decimal("1"),
            )
        )


def test_close_requires_resolved(monkeypatch):
    service = MaintenanceService()
    repo = _FakeRepo()
    _setup(monkeypatch, repo)

    with pytest.raises(OperationNotAllowedError):
        service.close_request(10)


def test_add_work_log_invalid(monkeypatch):
    service = MaintenanceService()
    repo = _FakeRepo()
    _setup(monkeypatch, repo)

    with pytest.raises(ValidationError):
        service.add_work_log_for_minutes(101, 0)


def test_add_work_log_success(monkeypatch):
    service = MaintenanceService()
    repo = _FakeRepo()
    _setup(monkeypatch, repo)

    lid = service.add_work_log_for_minutes(101, 20)

    assert lid == 888