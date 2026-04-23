"""Author: Quang - 25037726"""

from __future__ import annotations

from datetime import date
from datetime import datetime
from types import SimpleNamespace

import pytest

import src.services.auth_service as auth_service_module
from src.services.auth_service import AuthService


class _FakeResult:
    def __init__(self, row):
        self._row = row

    def first(self):
        return self._row

    def scalar_one(self):
        return self._row

    def all(self):
        return self._row


class _FakeSession:
    def __init__(self, row):
        self._row = row
        self.updated_last_login = None
        self.account_password_hash = "stored_hash"
        self.updated_password_hash = None
        self.request_lookup_row = None
        self.pending_reset_request_row = None
        self.expired_requests_checked = False
        self.reset_request_insert_payload = None
        self.audit_log_payload = None
        self.last_insert_id = 71

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def execute(self, query, params=None):
        query_text = str(query)
        if "SELECT a.id AS account_id, a.status, e.office_id" in query_text:
            return _FakeResult(self.request_lookup_row)
        if "SELECT a.id AS account_id, a.username, a.password_hash, a.status, a.last_login_at" in query_text:
            return _FakeResult(self._row)
        if "UPDATE account SET last_login_at" in query_text:
            self.updated_last_login = params["last_login_at"]
            return _FakeResult(None)
        if "SELECT password_hash" in query_text:
            return _FakeResult(SimpleNamespace(password_hash=self.account_password_hash))
        if "UPDATE account SET password_hash" in query_text:
            self.updated_password_hash = params["password_hash"]
            return _FakeResult(None)
        if "UPDATE password_reset_request " in query_text and "SET status = 'EXPIRED'" in query_text:
            self.expired_requests_checked = True
            return _FakeResult(None)
        if "FROM password_reset_request " in query_text and "AND status = 'PENDING'" in query_text:
            return _FakeResult(self.pending_reset_request_row)
        if "INSERT INTO password_reset_request" in query_text:
            self.reset_request_insert_payload = params
            return _FakeResult(None)
        if "INSERT INTO audit_log" in query_text:
            self.audit_log_payload = params
            return _FakeResult(None)
        if "SELECT LAST_INSERT_ID() AS id" in query_text:
            return _FakeResult(self.last_insert_id)
        return _FakeResult(None)


class _RegisterSession:
    def __init__(self) -> None:
        self.executed_queries: list[tuple[str, dict | None]] = []
        self.last_insert_ids = [101, 202]
        self.ni_lookup_row = None
        self.usernames = []

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def execute(self, query, params=None):
        query_text = str(query)
        self.executed_queries.append((query_text, params))
        if "SELECT id FROM office WHERE id = :office_id AND is_active = TRUE LIMIT 1" in query_text:
            return _FakeResult(SimpleNamespace(id=7))
        if "SELECT 1 FROM employee WHERE LOWER(personal_email) = :personal_email LIMIT 1" in query_text:
            return _FakeResult(None)
        if "SELECT 1 FROM employee WHERE ni_hash = :ni_hash LIMIT 1" in query_text:
            return _FakeResult(self.ni_lookup_row)
        if "SELECT username " in query_text and "FROM account " in query_text:
            return _FakeResult([SimpleNamespace(username=value) for value in self.usernames])
        if "SELECT LAST_INSERT_ID() AS id" in query_text:
            return _FakeResult(self.last_insert_ids.pop(0))
        if "SELECT COALESCE(MAX(id), 0) + 1 AS next_id FROM employee" in query_text:
            return _FakeResult(SimpleNamespace(next_id=12))
        return _FakeResult(None)



@pytest.fixture(autouse=True)
def _clear_session_state():
    auth_service_module.session_state.clear()
    yield
    auth_service_module.session_state.clear()


def _build_login_row(status: str = "ACTIVE", role_code: str = "MANAGER"):
    return SimpleNamespace(
        account_id=11,
        username="alice",
        password_hash="stored_hash",
        status=status,
        office_id=7,
        office_name="Head Office",
        city_name="Bristol",
        role_code=role_code,
    )


def test_login_returns_none_for_missing_credentials(monkeypatch):
    service = AuthService()
    monkeypatch.setattr(auth_service_module, "get_session", lambda: _FakeSession(_build_login_row()))

    assert service.login("", "password") is None
    assert service.login("alice", "") is None


def test_login_returns_none_when_user_not_found(monkeypatch):
    service = AuthService()
    monkeypatch.setattr(auth_service_module, "get_session", lambda: _FakeSession(None))

    assert service.login("missing", "password") is None


def test_login_returns_none_when_status_not_active(monkeypatch):
    service = AuthService()
    monkeypatch.setattr(
        auth_service_module,
        "get_session",
        lambda: _FakeSession(_build_login_row(status="LOCKED")),
    )

    assert service.login("alice", "password") is None


def test_login_returns_none_when_password_invalid(monkeypatch):
    service = AuthService()
    monkeypatch.setattr(auth_service_module, "get_session", lambda: _FakeSession(_build_login_row()))
    monkeypatch.setattr(auth_service_module, "verify_password", lambda _p, _h: False)

    assert service.login("alice", "bad") is None


def test_login_success_sets_current_user_and_last_login(monkeypatch):
    fake_session = _FakeSession(_build_login_row(role_code="FINANCE_MANAGER"))
    service = AuthService()

    monkeypatch.setattr(auth_service_module, "get_session", lambda: fake_session)
    monkeypatch.setattr(auth_service_module, "verify_password", lambda _p, _h: True)

    logged_in = service.login("alice", "correct")

    assert logged_in is not None
    assert logged_in.id == 11
    assert logged_in.username == "alice"
    assert logged_in.role == "finance"
    assert logged_in.office_id == 7
    assert logged_in.office_name == "Head Office"
    assert logged_in.city_name == "Bristol"
    assert isinstance(logged_in.logged_in_at, datetime)
    assert fake_session.updated_last_login is not None
    assert service.get_current_user() == logged_in


def test_get_allowed_screens_returns_ordered_subset():
    service = AuthService()
    user = SimpleNamespace(role="finance")

    screens = service.get_allowed_screens(user)

    assert screens == ["Dashboard", "User Settings", "Payments", "Reports"]


def test_manager_has_user_management_and_user_settings_screens():
    service = AuthService()
    user = SimpleNamespace(role="manager")

    screens = service.get_allowed_screens(user)

    assert "User Settings" in screens
    assert "User Management" in screens


def test_can_access_screen_respects_role_and_location_scope():
    service = AuthService()
    scoped_user = SimpleNamespace(role="front-desk", office_id=10)
    manager_user = SimpleNamespace(role="manager", office_id=10)
    global_user = SimpleNamespace(role="admin", office_id=None)

    assert service.can_access_screen(scoped_user, "Apartments", target_office_id=10) is True
    assert service.can_access_screen(scoped_user, "Apartments", target_office_id=11) is False
    assert service.can_access_screen(scoped_user, "Audit Logs") is False
    assert service.can_access_screen(manager_user, "Reports", target_office_id=11) is True
    assert service.can_access_screen(global_user, "User Management", target_office_id=999) is True


def test_change_password_rejects_short_or_same_password(monkeypatch):
    fake_session = _FakeSession(_build_login_row())
    service = AuthService()
    monkeypatch.setattr(auth_service_module, "get_session", lambda: fake_session)

    with pytest.raises(auth_service_module.ValidationError):
        service.change_password(account_id=11, current_password="oldpass123", new_password="short")

    with pytest.raises(auth_service_module.ValidationError):
        service.change_password(account_id=11, current_password="samepass1", new_password="samepass1")


def test_change_password_rejects_wrong_current_password(monkeypatch):
    fake_session = _FakeSession(_build_login_row())
    service = AuthService()
    monkeypatch.setattr(auth_service_module, "get_session", lambda: fake_session)
    monkeypatch.setattr(auth_service_module, "verify_password", lambda _p, _h: False)

    with pytest.raises(auth_service_module.ValidationError):
        service.change_password(account_id=11, current_password="wrongpass", new_password="newpass123")

    assert fake_session.updated_password_hash is None


def test_change_password_updates_hash_when_current_password_is_valid(monkeypatch):
    fake_session = _FakeSession(_build_login_row())
    service = AuthService()
    monkeypatch.setattr(auth_service_module, "get_session", lambda: fake_session)
    monkeypatch.setattr(auth_service_module, "verify_password", lambda _p, _h: True)
    monkeypatch.setattr(auth_service_module, "hash_password", lambda _p: "new_hash")

    service.change_password(account_id=11, current_password="oldpass123", new_password="newpass123")

    assert fake_session.updated_password_hash == "new_hash"


def test_request_password_reset_creates_request_and_audit_log(monkeypatch):
    fake_session = _FakeSession(_build_login_row())
    fake_session.request_lookup_row = SimpleNamespace(account_id=11, status="ACTIVE", office_id=7)
    service = AuthService()

    monkeypatch.setattr(auth_service_module, "get_session", lambda: fake_session)
    monkeypatch.setattr(auth_service_module, "generate_token_hash", lambda: "token_hash_123")

    service.request_password_reset(username="alice", email="manager1.alice@paragonBristol.com")

    assert fake_session.expired_requests_checked is True
    assert fake_session.reset_request_insert_payload is not None
    assert fake_session.reset_request_insert_payload["account_id"] == 11
    assert fake_session.reset_request_insert_payload["token_hash"] == "token_hash_123"
    assert fake_session.audit_log_payload is not None
    assert fake_session.audit_log_payload["account_id"] == 11
    assert fake_session.audit_log_payload["status"] == "PENDING"


def test_request_password_reset_ignores_unknown_account(monkeypatch):
    fake_session = _FakeSession(_build_login_row())
    service = AuthService()

    monkeypatch.setattr(auth_service_module, "get_session", lambda: fake_session)

    service.request_password_reset(username="missing", email="missing@example.com")

    assert fake_session.reset_request_insert_payload is None
    assert fake_session.audit_log_payload is None


def test_request_password_reset_ignores_disabled_account(monkeypatch):
    fake_session = _FakeSession(_build_login_row())
    fake_session.request_lookup_row = SimpleNamespace(account_id=11, status="DISABLED", office_id=7)
    service = AuthService()

    monkeypatch.setattr(auth_service_module, "get_session", lambda: fake_session)

    service.request_password_reset(username="alice", email="manager1.alice@paragonBristol.com")

    assert fake_session.reset_request_insert_payload is None


def test_request_password_reset_does_not_duplicate_pending_request(monkeypatch):
    fake_session = _FakeSession(_build_login_row())
    fake_session.request_lookup_row = SimpleNamespace(account_id=11, status="ACTIVE", office_id=7)
    fake_session.pending_reset_request_row = SimpleNamespace(id=91)
    service = AuthService()

    monkeypatch.setattr(auth_service_module, "get_session", lambda: fake_session)

    service.request_password_reset(username="alice", email="manager1.alice@paragonBristol.com")

    assert fake_session.reset_request_insert_payload is None
    assert fake_session.audit_log_payload is None


def test_register_account_auto_generates_username_and_does_not_assign_default_role(monkeypatch):
    fake_session = _RegisterSession()
    service = AuthService()

    monkeypatch.setattr(auth_service_module, "get_session", lambda: fake_session)
    monkeypatch.setattr(auth_service_module, "hash_password", lambda _p: "hashed_password")
    monkeypatch.setattr(auth_service_module, "hash_ni_number", lambda _ni: b"ni_hash")
    monkeypatch.setattr(auth_service_module, "encode_ni_number", lambda _ni: b"ni_cipher")

    registration = service.register_account(
        auth_service_module.RegisterAccountData(
            password="Password123",
            first_name="Huy Quang",
            last_name="Phung",
            dob=date(2000, 1, 1),
            office_id=7,
            personal_email="hq.phung@example.com",
            ni_number="AB123456C",
            phone="07123456789",
        )
    )

    assert registration.account_id == 101
    assert registration.username == "hq1-phung"
    account_insert = next(
        params
        for query, params in fake_session.executed_queries
        if "INSERT INTO account" in query
    )
    assert account_insert["username"] == "hq1-phung"
    assert any("INSERT INTO employee_account" in query for query, _ in fake_session.executed_queries)
    employee_insert = next(
        params
        for query, params in fake_session.executed_queries
        if "INSERT INTO employee (" in query
    )
    assert employee_insert["personal_email"] == "hq.phung@example.com"
    assert employee_insert["ni_cipher"] == b"ni_cipher"
    assert employee_insert["ni_hash"] == b"ni_hash"
    assert not any("INSERT INTO employee_role_assignment" in query for query, _ in fake_session.executed_queries)


def test_register_account_requires_personal_email():
    service = AuthService()

    with pytest.raises(auth_service_module.ValidationError):
        service.register_account(
            auth_service_module.RegisterAccountData(
                password="Password123",
                first_name="New",
                last_name="User",
                dob=date(2000, 1, 1),
                office_id=7,
                personal_email=None,
                ni_number="AB123456C",
                phone="07123456789",
            )
        )


def test_register_account_requires_ni_number():
    service = AuthService()

    with pytest.raises(auth_service_module.ValidationError):
        service.register_account(
            auth_service_module.RegisterAccountData(
                password="Password123",
                first_name="New",
                last_name="User",
                dob=date(2000, 1, 1),
                office_id=7,
                personal_email="new.user@example.com",
                ni_number=None,
                phone="07123456789",
            )
        )


def test_register_account_rejects_duplicate_ni_number(monkeypatch):
    fake_session = _RegisterSession()
    fake_session.ni_lookup_row = SimpleNamespace(id=1)
    service = AuthService()

    monkeypatch.setattr(auth_service_module, "get_session", lambda: fake_session)
    monkeypatch.setattr(auth_service_module, "hash_ni_number", lambda _ni: b"ni_hash")

    with pytest.raises(auth_service_module.DuplicateError):
        service.register_account(
            auth_service_module.RegisterAccountData(
                password="Password123",
                first_name="New",
                last_name="User",
                dob=date(2000, 1, 1),
                office_id=7,
                personal_email="new.user@example.com",
                ni_number="AB123456C",
                phone="07123456789",
            )
        )


def test_register_account_username_number_increments_for_same_initials(monkeypatch):
    fake_session = _RegisterSession()
    fake_session.usernames = ["hq1-phung", "hq2-tran", "p1-nguyen"]
    service = AuthService()

    monkeypatch.setattr(auth_service_module, "get_session", lambda: fake_session)
    monkeypatch.setattr(auth_service_module, "hash_password", lambda _p: "hashed_password")
    monkeypatch.setattr(auth_service_module, "hash_ni_number", lambda _ni: b"ni_hash")
    monkeypatch.setattr(auth_service_module, "encode_ni_number", lambda _ni: b"ni_cipher")

    registration = service.register_account(
        auth_service_module.RegisterAccountData(
            password="Password123",
            first_name="Huy Quang",
            last_name="Le",
            dob=date(2000, 1, 1),
            office_id=7,
            personal_email="hq.le@example.com",
            ni_number="AB123456C",
            phone="07123456789",
        )
    )

    assert registration.username == "hq3-le"
