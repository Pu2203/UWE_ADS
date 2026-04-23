from __future__ import annotations

from datetime import date
from datetime import datetime
import sys
import types

import pytest

_fake_session_manager = types.ModuleType("src.database.session_manager")
_fake_session_manager.get_session = lambda: None
sys.modules.setdefault("src.database.session_manager", _fake_session_manager)

import src.services.complaint_service as complaint_service_module
from src.core.exceptions import NotFoundError
from src.core.exceptions import ValidationError
from src.repositories.complaint_repository import ComplaintRecord
from src.services.complaint_service import ComplaintService


class _FakeSession:
    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


class _FakeRepo:
    def __init__(self) -> None:
        self.tenant_exists_result = True
        self.apartment_exists_result = True
        self.created_payload = None
        self.next_complaint_id = 101
        self.by_id: dict[int, ComplaintRecord] = {}
        self.rows: list[ComplaintRecord] = []
        self.employee_id_by_account = 55
        self.last_update_payload = None

    def tenant_exists(self, _tenant_id: int) -> bool:
        return self.tenant_exists_result

    def apartment_exists(self, _apartment_id: int) -> bool:
        return self.apartment_exists_result

    def create(self, **kwargs) -> int:
        self.created_payload = dict(kwargs)
        complaint_id = self.next_complaint_id
        self.next_complaint_id += 1
        record = ComplaintRecord(
            id=complaint_id,
            tenant_id=int(kwargs["tenant_id"]),
            apartment_id=kwargs["apartment_id"],
            handled_by_employee_id=None,
            description=str(kwargs["description"]),
            date_submitted=kwargs["date_submitted"],
            complaint_status=str(kwargs["complaint_status"]),
            closed_at=None,
        )
        self.by_id[complaint_id] = record
        self.rows.insert(0, record)
        return complaint_id

    def get_by_id(self, complaint_id: int) -> ComplaintRecord | None:
        return self.by_id.get(complaint_id)

    def get_all(self) -> list[ComplaintRecord]:
        return list(self.rows)

    def find_by_tenant(self, tenant_id: int) -> list[ComplaintRecord]:
        return [row for row in self.rows if row.tenant_id == tenant_id]

    def find_by_status(self, status: str) -> list[ComplaintRecord]:
        return [row for row in self.rows if row.complaint_status == status]

    def get_employee_id_by_account(self, _account_id: int) -> int | None:
        return self.employee_id_by_account

    def update_status(
        self,
        complaint_id: int,
        complaint_status: str,
        handled_by_employee_id: int | None,
        closed_at: datetime | None,
    ) -> None:
        record = self.by_id.get(complaint_id)
        if record is None:
            return
        updated = ComplaintRecord(
            id=record.id,
            tenant_id=record.tenant_id,
            apartment_id=record.apartment_id,
            handled_by_employee_id=handled_by_employee_id,
            description=record.description,
            date_submitted=record.date_submitted,
            complaint_status=complaint_status,
            closed_at=closed_at,
        )
        self.by_id[complaint_id] = updated
        self.rows = [updated if row.id == complaint_id else row for row in self.rows]
        self.last_update_payload = {
            "complaint_id": complaint_id,
            "complaint_status": complaint_status,
            "handled_by_employee_id": handled_by_employee_id,
            "closed_at": closed_at,
        }


def _wire(monkeypatch, fake_repo: _FakeRepo) -> None:
    monkeypatch.setattr(complaint_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(complaint_service_module, "ComplaintRepository", lambda _s: fake_repo)


def test_submit_complaint_raises_for_missing_tenant(monkeypatch):
    service = ComplaintService()
    fake_repo = _FakeRepo()
    fake_repo.tenant_exists_result = False
    _wire(monkeypatch, fake_repo)

    with pytest.raises(NotFoundError, match="Tenant with ID 7 does not exist"):
        service.submit_complaint(tenant_id=7, apartment_id=2, description="Noise issue")


def test_submit_complaint_raises_for_missing_apartment(monkeypatch):
    service = ComplaintService()
    fake_repo = _FakeRepo()
    fake_repo.apartment_exists_result = False
    _wire(monkeypatch, fake_repo)

    with pytest.raises(NotFoundError, match="Apartment with ID 2 does not exist"):
        service.submit_complaint(tenant_id=7, apartment_id=2, description="Noise issue")


def test_submit_complaint_creates_open_complaint(monkeypatch):
    service = ComplaintService()
    fake_repo = _FakeRepo()
    _wire(monkeypatch, fake_repo)

    complaint_id = service.submit_complaint(tenant_id=7, apartment_id=2, description=" Noise issue ")

    assert complaint_id == 101
    assert fake_repo.created_payload is not None
    assert fake_repo.created_payload["tenant_id"] == 7
    assert fake_repo.created_payload["apartment_id"] == 2
    assert fake_repo.created_payload["description"] == "Noise issue"
    assert fake_repo.created_payload["complaint_status"] == "OPEN"
    assert fake_repo.created_payload["date_submitted"] == date.today()


def test_list_by_status_rejects_invalid_value(monkeypatch):
    service = ComplaintService()
    fake_repo = _FakeRepo()
    _wire(monkeypatch, fake_repo)

    with pytest.raises(ValidationError, match="Invalid status"):
        service.list_by_status("WAITING")


def test_update_status_sets_employee_and_closed_at(monkeypatch):
    service = ComplaintService()
    fake_repo = _FakeRepo()
    fake_repo.by_id[1] = ComplaintRecord(
        id=1,
        tenant_id=7,
        apartment_id=2,
        handled_by_employee_id=None,
        description="Noise issue",
        date_submitted=date(2026, 4, 1),
        complaint_status="OPEN",
        closed_at=None,
    )
    fake_repo.rows = [fake_repo.by_id[1]]
    _wire(monkeypatch, fake_repo)

    service.update_status(complaint_id=1, new_status="CLOSED", handled_by_employee_id=999)

    assert fake_repo.last_update_payload is not None
    assert fake_repo.last_update_payload["complaint_status"] == "CLOSED"
    assert fake_repo.last_update_payload["handled_by_employee_id"] == 55
    assert fake_repo.last_update_payload["closed_at"] is not None


def test_update_status_rejects_closed_complaint(monkeypatch):
    service = ComplaintService()
    fake_repo = _FakeRepo()
    fake_repo.by_id[1] = ComplaintRecord(
        id=1,
        tenant_id=7,
        apartment_id=2,
        handled_by_employee_id=10,
        description="Noise issue",
        date_submitted=date(2026, 4, 1),
        complaint_status="CLOSED",
        closed_at=datetime(2026, 4, 2, 9, 0),
    )
    fake_repo.rows = [fake_repo.by_id[1]]
    _wire(monkeypatch, fake_repo)

    with pytest.raises(ValidationError, match="Cannot update a closed complaint"):
        service.update_status(complaint_id=1, new_status="RESOLVED", handled_by_employee_id=999)
