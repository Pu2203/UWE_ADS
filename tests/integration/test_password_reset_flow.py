"""Author: Quang - 25037726"""

from __future__ import annotations

from datetime import datetime
from datetime import timezone
from types import SimpleNamespace

import src.services.auth_service as auth_service_module
import src.services.user_service as user_service_module
from src.services.auth_service import AuthService
from src.services.user_service import UserService


class _FakeResult:
    def __init__(self, row):
        self._row = row
        self.rowcount = 1 if row is not False else 0

    def first(self):
        return self._row

    def scalar_one(self):
        return self._row


class _StatefulSession:
    def __init__(self):
        self.account = {
            "id": 11,
            "username": "alice",
            "password_hash": "hashed::oldpass123",
            "status": "ACTIVE",
            "office_id": 7,
            "office_name": "Head Office",
            "city_name": "Bristol",
            "role_code": "MANAGER",
            "personal_email": "alice@example.com",
            "business_email": "manager1.stone@paragonBristol.com",
        }
        self.password_reset_request = None
        self.audit_events = []
        self.last_insert_id = 0

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def execute(self, query, params=None):
        query_text = str(query)
        params = params or {}

        if "SELECT a.id AS account_id, a.username, a.password_hash, a.status, a.last_login_at" in query_text:
            if params.get("username") != self.account["username"]:
                return _FakeResult(None)
            return _FakeResult(
                SimpleNamespace(
                    account_id=self.account["id"],
                    username=self.account["username"],
                    password_hash=self.account["password_hash"],
                    status=self.account["status"],
                    office_id=self.account["office_id"],
                    office_name=self.account["office_name"],
                    city_name=self.account["city_name"],
                    role_code=self.account["role_code"],
                )
            )

        if "UPDATE account SET last_login_at" in query_text:
            return _FakeResult(None)

        if "SELECT password_hash " in query_text:
            return _FakeResult(SimpleNamespace(password_hash=self.account["password_hash"]))

        if "UPDATE account SET password_hash = :password_hash WHERE id = :account_id" in query_text:
            self.account["password_hash"] = params["password_hash"]
            return _FakeResult(None)

        if "UPDATE password_reset_request " in query_text and "SET status = 'EXPIRED'" in query_text:
            if self.password_reset_request is not None and self.password_reset_request["status"] == "PENDING":
                if self.password_reset_request["expires_at"] <= params["now_utc"]:
                    self.password_reset_request["status"] = "EXPIRED"
            return _FakeResult(None)

        if "SELECT a.id AS account_id, a.status, e.office_id " in query_text:
            username_matches = params.get("username") == self.account["username"]
            email_matches = params.get("email") == self.account["business_email"].lower()
            if not username_matches or not email_matches:
                return _FakeResult(None)
            return _FakeResult(
                SimpleNamespace(
                    account_id=self.account["id"],
                    status=self.account["status"],
                    office_id=self.account["office_id"],
                )
            )

        if "FROM password_reset_request " in query_text and "AND status = 'PENDING'" in query_text:
            if self.password_reset_request is None or self.password_reset_request["status"] != "PENDING":
                return _FakeResult(None)
            return _FakeResult(SimpleNamespace(id=self.password_reset_request["id"]))

        if "INSERT INTO password_reset_request" in query_text:
            self.last_insert_id = 81
            self.password_reset_request = {
                "id": self.last_insert_id,
                "account_id": params["account_id"],
                "token_hash": params["token_hash"],
                "requested_at": datetime.now(timezone.utc),
                "expires_at": params["expires_at"],
                "used_at": None,
                "status": "PENDING",
            }
            return _FakeResult(None)

        if "INSERT INTO audit_log" in query_text:
            self.audit_events.append(params)
            return _FakeResult(None)

        if "SELECT LAST_INSERT_ID() AS id" in query_text:
            return _FakeResult(self.last_insert_id)

        return _FakeResult(None)


class _StatefulUserRepo:
    def __init__(self, session: _StatefulSession) -> None:
        self._session = session

    def expire_password_reset_requests(self, now_utc):
        if (
            self._session.password_reset_request is not None
            and self._session.password_reset_request["status"] == "PENDING"
            and self._session.password_reset_request["expires_at"] <= now_utc
        ):
            self._session.password_reset_request["status"] = "EXPIRED"

    def get_user(self, account_id, office_id=None):
        if int(account_id) != self._session.account["id"]:
            return None
        if office_id is not None and int(office_id) != self._session.account["office_id"]:
            return None
        return SimpleNamespace(
            account_id=self._session.account["id"],
            employee_id=55,
            username=self._session.account["username"],
            account_status=self._session.account["status"],
            first_name="Alice",
            last_name="Stone",
            personal_email=self._session.account["personal_email"],
            business_email=self._session.account["business_email"],
            phone="07111",
            employment_status="ACTIVE",
            office_id=self._session.account["office_id"],
            office_name=self._session.account["office_name"],
            city_name=self._session.account["city_name"],
            role_code="MANAGER",
            role_name="Manager",
            password_reset_status=(
                self._session.password_reset_request["status"]
                if self._session.password_reset_request is not None
                else None
            ),
            password_reset_requested_at=(
                self._session.password_reset_request["requested_at"]
                if self._session.password_reset_request is not None
                else None
            ),
            password_reset_expires_at=(
                self._session.password_reset_request["expires_at"]
                if self._session.password_reset_request is not None
                else None
            ),
        )

    def get_latest_password_reset_request(self, account_id):
        if (
            self._session.password_reset_request is None
            or int(account_id) != self._session.account["id"]
        ):
            return None
        request = self._session.password_reset_request
        return SimpleNamespace(
            id=request["id"],
            account_id=request["account_id"],
            status=request["status"],
            requested_at=request["requested_at"],
            expires_at=request["expires_at"],
        )

    def update_account_password(self, account_id, password_hash):
        if int(account_id) != self._session.account["id"]:
            return False
        self._session.account["password_hash"] = password_hash
        self._session.account["status"] = "ACTIVE"
        return True

    def mark_password_reset_request_used(self, request_id, used_at):
        if self._session.password_reset_request is None:
            return False
        if int(request_id) != self._session.password_reset_request["id"]:
            return False
        self._session.password_reset_request["status"] = "USED"
        self._session.password_reset_request["used_at"] = used_at
        return True

    def cancel_other_password_reset_requests(self, account_id, exclude_request_id):
        _ = account_id
        _ = exclude_request_id


def test_password_reset_request_then_issue_then_login_and_change_password(monkeypatch):
    session = _StatefulSession()
    auth_service = AuthService()
    user_service = UserService()

    monkeypatch.setattr(auth_service_module, "get_session", lambda: session)
    monkeypatch.setattr(user_service_module, "get_session", lambda: session)
    monkeypatch.setattr(user_service_module, "UserRepository", lambda _s: _StatefulUserRepo(session))
    monkeypatch.setattr(auth_service_module, "generate_token_hash", lambda: "reset_token_hash")
    monkeypatch.setattr(user_service_module, "generate_temporary_password", lambda: "TempPass123")
    monkeypatch.setattr(auth_service_module, "hash_password", lambda password: f"hashed::{password}")
    monkeypatch.setattr(user_service_module, "hash_password", lambda password: f"hashed::{password}")
    monkeypatch.setattr(
        auth_service_module,
        "verify_password",
        lambda password, password_hash: password_hash == f"hashed::{password}",
    )
    monkeypatch.setattr(
        user_service_module.session_state,
        "get_current_user",
        lambda: SimpleNamespace(id=99, office_id=7),
    )

    auth_service.request_password_reset(username="alice", email="manager1.stone@paragonBristol.com")

    assert session.password_reset_request is not None
    assert session.password_reset_request["status"] == "PENDING"

    temporary_password = user_service.issue_temporary_password(
        actor_role="manager",
        account_id=11,
        actor_office_id=7,
    )

    assert temporary_password == "TempPass123"
    assert session.password_reset_request["status"] == "USED"

    logged_in = auth_service.login("alice", "TempPass123")
    assert logged_in is not None
    assert logged_in.username == "alice"

    auth_service.change_password(
        account_id=11,
        current_password="TempPass123",
        new_password="NewPass123",
    )
    assert session.account["password_hash"] == "hashed::NewPass123"
