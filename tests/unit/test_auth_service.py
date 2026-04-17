from __future__ import annotations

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


class _FakeSession:
    def __init__(self, row):
        self._row = row
        self.updated_last_login = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def execute(self, query, params=None):
        query_text = str(query)
        if "SELECT a.id AS account_id" in query_text:
            return _FakeResult(self._row)
        if "UPDATE account SET last_login_at" in query_text:
            self.updated_last_login = params["last_login_at"]
            return _FakeResult(None)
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

    assert screens == ["Dashboard", "Payments", "Reports"]


def test_can_access_screen_respects_role_and_location_scope():
    service = AuthService()
    scoped_user = SimpleNamespace(role="manager", office_id=10)
    global_user = SimpleNamespace(role="admin", office_id=None)

    assert service.can_access_screen(scoped_user, "Reports", target_office_id=10) is True
    assert service.can_access_screen(scoped_user, "Reports", target_office_id=11) is False
    assert service.can_access_screen(scoped_user, "Audit Logs") is False
    assert service.can_access_screen(global_user, "User Management", target_office_id=999) is True
