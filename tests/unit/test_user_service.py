"""Author: Quang - 25037726"""

from __future__ import annotations

import sys
import types
from datetime import datetime
from datetime import timezone
from types import SimpleNamespace

import pytest

_fake_session_manager = types.ModuleType("src.database.session_manager")
_fake_session_manager.get_session = lambda: None
sys.modules.setdefault("src.database.session_manager", _fake_session_manager)

import src.services.user_service as user_service_module
from src.core.exceptions import NotFoundError
from src.core.exceptions import OperationNotAllowedError
from src.core.exceptions import ValidationError
from src.services.user_service import UserProfileUpdateData
from src.services.user_service import UserService


class _FakeSession:
    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


class _FakeRepo:
    def __init__(self):
        self.assigned_role_payload = None
        self.updated_profile_payload = None
        self.updated_account_status_payload = None
        self.updated_password_payload = None
        self.updated_business_email_payload = None
        self.created_office_payload = None
        self.updated_office_payload = None
        self.deleted_account_payload = None
        self.update_result = True
        self.update_account_status_result = True
        self.update_password_result = True
        self.update_business_email_result = True
        self.update_office_result = True
        self.delete_account_result = True
        self.office_exists_result = False
        self.personal_email_exists_result = False
        self.account_status_lookup = {100: "DISABLED", 101: "ACTIVE"}
        self.role_id_lookup = {"ADMIN": 1, "MANAGER": 2, "FRONT_DESK": 3}
        self.employee_lookup = {100: (55, 7)}
        self.latest_password_reset_request = None
        self.used_request_payload = None
        self.cancelled_reset_payload = None
        self.expire_calls = 0
        self.role_business_emails = {1: [], 2: ["manager1.manager@paragonBristol.com"], 3: []}

    def list_users(self, office_id=None):
        rows = [
            SimpleNamespace(
                account_id=100,
                employee_id=55,
                username="alice",
                account_status="ACTIVE",
                first_name="Alice",
                last_name="Stone",
                personal_email="alice@example.com",
                business_email="frontdesk1.stone@paragonBristol.com",
                phone="07111",
                employment_status="ACTIVE",
                office_id=7,
                office_name="Head Office",
                city_name="Bristol",
                role_code="FRONT_DESK",
                role_name="Front Desk Staff",
                password_reset_status="PENDING",
                password_reset_requested_at=datetime(2026, 4, 20, 9, 30, tzinfo=timezone.utc),
                password_reset_expires_at=datetime(2026, 4, 21, 9, 30, tzinfo=timezone.utc),
            ),
            SimpleNamespace(
                account_id=101,
                employee_id=56,
                username="bob",
                account_status="ACTIVE",
                first_name="Bob",
                last_name="Mills",
                personal_email="bob@example.com",
                business_email="manager1.mills@paragonLondon.com",
                phone="07222",
                employment_status="ACTIVE",
                office_id=9,
                office_name="London Office",
                city_name="London",
                role_code="MANAGER",
                role_name="Manager",
                password_reset_status=None,
                password_reset_requested_at=None,
                password_reset_expires_at=None,
            ),
        ]
        if office_id is None:
            return rows
        return [row for row in rows if int(row.office_id) == int(office_id)]

    def get_user(self, account_id, office_id=None):
        for row in self.list_users(office_id=office_id):
            if int(row.account_id) == int(account_id):
                return row
        return None

    def list_offices(self, office_id=None):
        rows = [
            SimpleNamespace(id=7, label="Head Office (Bristol)"),
            SimpleNamespace(id=9, label="London Office (London)"),
        ]
        if office_id is None:
            return rows
        return [row for row in rows if int(row.id) == int(office_id)]

    def office_exists(self, _office_name, exclude_office_id=None):
        _ = exclude_office_id
        return self.office_exists_result

    def create_office(self, **kwargs):
        self.created_office_payload = kwargs
        return 88

    def list_office_details(self):
        return [
            SimpleNamespace(
                id=7,
                office_name="Head Office",
                city_name="Bristol",
                line1="1 Temple Quay",
                postcode="BS1 6DG",
                phone="+44 117 000 0000",
                email="head.office@paragon.local",
                is_active=True,
            )
        ]

    def update_office_details(self, **kwargs):
        self.updated_office_payload = kwargs
        return self.update_office_result

    def list_roles(self):
        return [
            SimpleNamespace(code="ADMIN", name="Admin"),
            SimpleNamespace(code="MANAGER", name="Manager"),
            SimpleNamespace(code="FRONT_DESK", name="Front Desk Staff"),
        ]

    def update_user_profile(self, **kwargs):
        self.updated_profile_payload = kwargs
        return self.update_result

    def personal_email_exists(self, personal_email, exclude_account_id=None):
        _ = personal_email
        _ = exclude_account_id
        return self.personal_email_exists_result

    def get_account_status(self, account_id):
        return self.account_status_lookup.get(account_id)

    def update_account_status(self, account_id, status):
        self.updated_account_status_payload = {"account_id": account_id, "status": status}
        return self.update_account_status_result

    def expire_password_reset_requests(self, now_utc):
        _ = now_utc
        self.expire_calls += 1

    def get_latest_password_reset_request(self, account_id):
        _ = account_id
        return self.latest_password_reset_request

    def update_account_password(self, account_id, password_hash):
        self.updated_password_payload = {"account_id": account_id, "password_hash": password_hash}
        return self.update_password_result

    def list_role_business_emails(self, role_id, exclude_employee_id=None):
        _ = exclude_employee_id
        return self.role_business_emails.get(role_id, [])

    def update_business_email(self, employee_id, business_email):
        self.updated_business_email_payload = {
            "employee_id": employee_id,
            "business_email": business_email,
        }
        return self.update_business_email_result

    def mark_password_reset_request_used(self, request_id, used_at):
        self.used_request_payload = {"request_id": request_id, "used_at": used_at}
        return True

    def cancel_other_password_reset_requests(self, account_id, exclude_request_id):
        self.cancelled_reset_payload = {
            "account_id": account_id,
            "exclude_request_id": exclude_request_id,
        }

    def get_role_id(self, role_code):
        return self.role_id_lookup.get(role_code)

    def get_employee_id_and_office(self, account_id):
        return self.employee_lookup.get(account_id)

    def assign_role(self, employee_id, role_id, office_id):
        self.assigned_role_payload = {
            "employee_id": employee_id,
            "role_id": role_id,
            "office_id": office_id,
        }

    def delete_account(self, account_id, employee_id):
        self.deleted_account_payload = {
            "account_id": account_id,
            "employee_id": employee_id,
        }
        return self.delete_account_result


def _sample_update_data() -> UserProfileUpdateData:
    return UserProfileUpdateData(
        account_id=100,
        first_name="Alice",
        last_name="Stone",
        personal_email="alice@example.com",
        phone="07111",
        employment_status="ACTIVE",
        office_id=7,
    )


def test_list_users_requires_admin_or_manager(monkeypatch):
    service = UserService()
    fake_repo = _FakeRepo()
    monkeypatch.setattr(user_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(user_service_module, "UserRepository", lambda _s: fake_repo)

    with pytest.raises(OperationNotAllowedError):
        service.list_users(actor_role="front-desk")


def test_list_users_for_admin_returns_rows_from_same_office_only(monkeypatch):
    service = UserService()
    fake_repo = _FakeRepo()
    monkeypatch.setattr(user_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(user_service_module, "UserRepository", lambda _s: fake_repo)

    rows = service.list_users(actor_role="admin", actor_office_id=7)

    assert len(rows) == 1
    assert rows[0].username == "alice"
    assert rows[0].office_label == "Head Office (Bristol)"
    assert rows[0].password_reset_status == "PENDING"


def test_list_users_for_manager_returns_rows_from_all_offices(monkeypatch):
    service = UserService()
    fake_repo = _FakeRepo()
    monkeypatch.setattr(user_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(user_service_module, "UserRepository", lambda _s: fake_repo)

    rows = service.list_users(actor_role="manager", actor_office_id=7)

    assert len(rows) == 2


def test_update_user_profile_requires_admin_or_manager(monkeypatch):
    service = UserService()
    fake_repo = _FakeRepo()
    monkeypatch.setattr(user_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(user_service_module, "UserRepository", lambda _s: fake_repo)

    with pytest.raises(OperationNotAllowedError):
        service.update_user_profile(actor_role="maintenance", data=_sample_update_data())


def test_update_user_profile_validates_required_fields(monkeypatch):
    service = UserService()
    fake_repo = _FakeRepo()
    data = _sample_update_data()
    data.first_name = "   "
    monkeypatch.setattr(user_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(user_service_module, "UserRepository", lambda _s: fake_repo)

    with pytest.raises(ValidationError):
        service.update_user_profile(actor_role="admin", data=data, actor_office_id=7)


def test_update_user_profile_rejects_duplicate_personal_email(monkeypatch):
    service = UserService()
    fake_repo = _FakeRepo()
    fake_repo.personal_email_exists_result = True
    monkeypatch.setattr(user_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(user_service_module, "UserRepository", lambda _s: fake_repo)

    with pytest.raises(ValidationError):
        service.update_user_profile(actor_role="admin", data=_sample_update_data(), actor_office_id=7)


def test_update_user_profile_raises_when_user_not_found(monkeypatch):
    service = UserService()
    fake_repo = _FakeRepo()
    fake_repo.update_result = False
    monkeypatch.setattr(user_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(user_service_module, "UserRepository", lambda _s: fake_repo)

    with pytest.raises(NotFoundError):
        service.update_user_profile(actor_role="manager", data=_sample_update_data(), actor_office_id=7)


def test_update_user_profile_admin_cannot_move_user_to_another_office(monkeypatch):
    service = UserService()
    fake_repo = _FakeRepo()
    data = _sample_update_data()
    data.office_id = 9
    monkeypatch.setattr(user_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(user_service_module, "UserRepository", lambda _s: fake_repo)

    with pytest.raises(OperationNotAllowedError):
        service.update_user_profile(actor_role="admin", data=data, actor_office_id=7)


def test_assign_role_only_manager_can_assign_admin(monkeypatch):
    service = UserService()
    fake_repo = _FakeRepo()
    monkeypatch.setattr(user_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(user_service_module, "UserRepository", lambda _s: fake_repo)

    with pytest.raises(OperationNotAllowedError):
        service.assign_role(actor_role="admin", account_id=100, role_code="ADMIN", actor_office_id=7)


def test_assign_role_admin_cannot_assign_manager(monkeypatch):
    service = UserService()
    fake_repo = _FakeRepo()
    monkeypatch.setattr(user_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(user_service_module, "UserRepository", lambda _s: fake_repo)

    with pytest.raises(OperationNotAllowedError):
        service.assign_role(actor_role="admin", account_id=100, role_code="MANAGER", actor_office_id=7)


def test_assign_role_manager_can_assign_admin(monkeypatch):
    service = UserService()
    fake_repo = _FakeRepo()
    monkeypatch.setattr(user_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(user_service_module, "UserRepository", lambda _s: fake_repo)

    business_email = service.assign_role(
        actor_role="manager",
        account_id=100,
        role_code="ADMIN",
        actor_office_id=7,
    )

    assert fake_repo.assigned_role_payload == {
        "employee_id": 55,
        "role_id": 1,
        "office_id": 7,
    }
    assert business_email == "admin1.stone@paragonBristol.com"
    assert fake_repo.updated_business_email_payload == {
        "employee_id": 55,
        "business_email": "admin1.stone@paragonBristol.com",
    }


def test_list_roles_filters_based_on_actor(monkeypatch):
    service = UserService()
    fake_repo = _FakeRepo()
    monkeypatch.setattr(user_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(user_service_module, "UserRepository", lambda _s: fake_repo)

    admin_roles = service.list_roles(actor_role="admin")
    manager_roles = service.list_roles(actor_role="manager")

    assert [item.code for item in admin_roles] == ["FRONT_DESK"]
    assert [item.code for item in manager_roles] == ["ADMIN", "MANAGER", "FRONT_DESK"]


def test_approve_account_requires_admin_or_manager(monkeypatch):
    service = UserService()
    fake_repo = _FakeRepo()
    monkeypatch.setattr(user_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(user_service_module, "UserRepository", lambda _s: fake_repo)

    with pytest.raises(OperationNotAllowedError):
        service.approve_account(actor_role="front-desk", account_id=100)


def test_approve_account_activates_disabled_account(monkeypatch):
    service = UserService()
    fake_repo = _FakeRepo()
    monkeypatch.setattr(user_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(user_service_module, "UserRepository", lambda _s: fake_repo)

    service.approve_account(actor_role="admin", account_id=100, actor_office_id=7)

    assert fake_repo.updated_account_status_payload == {"account_id": 100, "status": "ACTIVE"}


def test_approve_account_rejects_active_account(monkeypatch):
    service = UserService()
    fake_repo = _FakeRepo()
    monkeypatch.setattr(user_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(user_service_module, "UserRepository", lambda _s: fake_repo)

    with pytest.raises(OperationNotAllowedError):
        service.approve_account(actor_role="manager", account_id=101)


def test_delete_account_requires_admin_or_manager(monkeypatch):
    service = UserService()
    fake_repo = _FakeRepo()
    monkeypatch.setattr(user_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(user_service_module, "UserRepository", lambda _s: fake_repo)

    with pytest.raises(OperationNotAllowedError):
        service.delete_account(actor_role="front-desk", account_id=100)


def test_delete_account_rejects_deleting_current_user(monkeypatch):
    service = UserService()
    fake_repo = _FakeRepo()
    monkeypatch.setattr(user_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(user_service_module, "UserRepository", lambda _s: fake_repo)
    monkeypatch.setattr(
        user_service_module.session_state,
        "get_current_user",
        lambda: SimpleNamespace(id=100, office_id=7),
    )

    with pytest.raises(OperationNotAllowedError):
        service.delete_account(actor_role="manager", account_id=100, actor_office_id=7)


def test_delete_account_deletes_target_and_writes_audit_log(monkeypatch):
    service = UserService()
    fake_repo = _FakeRepo()
    monkeypatch.setattr(user_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(user_service_module, "UserRepository", lambda _s: fake_repo)
    monkeypatch.setattr(
        user_service_module.session_state,
        "get_current_user",
        lambda: SimpleNamespace(id=999, office_id=7),
    )
    audit_calls = []
    monkeypatch.setattr(
        user_service_module,
        "write_audit_log",
        lambda **kwargs: audit_calls.append(kwargs),
    )

    service.delete_account(actor_role="manager", account_id=100, actor_office_id=7)

    assert fake_repo.deleted_account_payload == {"account_id": 100, "employee_id": 55}
    assert audit_calls[0]["account_id"] == 999
    assert audit_calls[0]["status"] == "DELETED"


def test_add_office_requires_admin_or_manager(monkeypatch):
    service = UserService()
    fake_repo = _FakeRepo()
    monkeypatch.setattr(user_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(user_service_module, "UserRepository", lambda _s: fake_repo)

    with pytest.raises(OperationNotAllowedError):
        service.add_office(
            actor_role="finance",
            data=user_service_module.OfficeCreateData(office_name="Leeds Office", city_name="Leeds"),
        )


def test_add_office_creates_new_office(monkeypatch):
    service = UserService()
    fake_repo = _FakeRepo()
    monkeypatch.setattr(user_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(user_service_module, "UserRepository", lambda _s: fake_repo)

    created = service.add_office(
        actor_role="admin",
        data=user_service_module.OfficeCreateData(
            office_name="Leeds Office",
            city_name="Leeds",
            line1="1 Boar Lane",
            postcode="LS1 5DA",
            phone="+44 113 000 0000",
            email="leeds.office@paragon.local",
        ),
    )

    assert created.id == 88
    assert created.label == "Leeds Office (Leeds)"
    assert fake_repo.created_office_payload is not None
    assert fake_repo.created_office_payload["office_name"] == "Leeds Office"


def test_add_office_rejects_duplicate_name(monkeypatch):
    service = UserService()
    fake_repo = _FakeRepo()
    fake_repo.office_exists_result = True
    monkeypatch.setattr(user_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(user_service_module, "UserRepository", lambda _s: fake_repo)

    with pytest.raises(ValidationError):
        service.add_office(
            actor_role="manager",
            data=user_service_module.OfficeCreateData(office_name="Bristol Office", city_name="Bristol"),
        )


def test_update_office_requires_manager(monkeypatch):
    service = UserService()
    fake_repo = _FakeRepo()
    monkeypatch.setattr(user_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(user_service_module, "UserRepository", lambda _s: fake_repo)

    with pytest.raises(OperationNotAllowedError):
        service.update_office(
            actor_role="admin",
            data=user_service_module.OfficeUpdateData(
                office_id=7,
                office_name="Head Office",
                city_name="Bristol",
                line1="1 Temple Quay",
                postcode="BS1 6DG",
                phone="+44 117 000 0000",
                email="head.office@paragon.local",
                is_active=True,
            ),
        )


def test_update_office_manager_can_edit_details(monkeypatch):
    service = UserService()
    fake_repo = _FakeRepo()
    monkeypatch.setattr(user_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(user_service_module, "UserRepository", lambda _s: fake_repo)

    service.update_office(
        actor_role="manager",
        data=user_service_module.OfficeUpdateData(
            office_id=7,
            office_name="Head Office Updated",
            city_name="Bristol",
            line1="2 Temple Quay",
            postcode="BS1 6DG",
            phone="+44 117 123 1234",
            email="updated@paragon.local",
            is_active=True,
        ),
    )

    assert fake_repo.updated_office_payload is not None
    assert fake_repo.updated_office_payload["office_id"] == 7
    assert fake_repo.updated_office_payload["office_name"] == "Head Office Updated"


def test_issue_temporary_password_requires_pending_request(monkeypatch):
    service = UserService()
    fake_repo = _FakeRepo()
    monkeypatch.setattr(user_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(user_service_module, "UserRepository", lambda _s: fake_repo)

    with pytest.raises(OperationNotAllowedError):
        service.issue_temporary_password(actor_role="manager", account_id=100, actor_office_id=7)


def test_issue_temporary_password_respects_admin_scope(monkeypatch):
    service = UserService()
    fake_repo = _FakeRepo()
    fake_repo.latest_password_reset_request = SimpleNamespace(
        id=77,
        account_id=101,
        status="PENDING",
        requested_at=datetime(2026, 4, 20, 9, 30, tzinfo=timezone.utc),
        expires_at=datetime(2026, 4, 21, 9, 30, tzinfo=timezone.utc),
    )
    monkeypatch.setattr(user_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(user_service_module, "UserRepository", lambda _s: fake_repo)

    with pytest.raises(NotFoundError):
        service.issue_temporary_password(actor_role="admin", account_id=101, actor_office_id=7)


def test_issue_temporary_password_updates_hash_and_marks_request_used(monkeypatch):
    service = UserService()
    fake_repo = _FakeRepo()
    fake_repo.latest_password_reset_request = SimpleNamespace(
        id=77,
        account_id=100,
        status="PENDING",
        requested_at=datetime(2026, 4, 20, 9, 30, tzinfo=timezone.utc),
        expires_at=datetime(2026, 4, 21, 9, 30, tzinfo=timezone.utc),
    )
    monkeypatch.setattr(user_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(user_service_module, "UserRepository", lambda _s: fake_repo)
    monkeypatch.setattr(user_service_module, "generate_temporary_password", lambda: "TempPass123")
    monkeypatch.setattr(user_service_module, "hash_password", lambda _p: "hashed_temp_pass")
    monkeypatch.setattr(
        user_service_module.session_state,
        "get_current_user",
        lambda: SimpleNamespace(id=999, office_id=7),
    )
    audit_calls = []
    monkeypatch.setattr(
        user_service_module,
        "write_audit_log",
        lambda **kwargs: audit_calls.append(kwargs),
    )

    temporary_password = service.issue_temporary_password(
        actor_role="manager",
        account_id=100,
        actor_office_id=7,
    )

    assert temporary_password == "TempPass123"
    assert fake_repo.updated_password_payload == {
        "account_id": 100,
        "password_hash": "hashed_temp_pass",
    }
    assert fake_repo.used_request_payload is not None
    assert fake_repo.cancelled_reset_payload == {"account_id": 100, "exclude_request_id": 77}
    assert audit_calls[0]["account_id"] == 999
