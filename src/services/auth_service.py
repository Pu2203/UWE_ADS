from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import text

from src.core.security import verify_password
from src.core.session_state import SessionUser
from src.core.session_state import session_state
from src.database.session_manager import get_session

ROLE_SCREEN_PERMISSIONS: dict[str, set[str]] = {
    "admin": {
        "Dashboard",
        "Tenants",
        "Apartments",
        "Leases",
        "Payments",
        "Maintenance",
        "Complaints",
        "Reports",
        "User Management",
        "Audit Logs",
    },
    "manager": {
        "Dashboard",
        "Tenants",
        "Apartments",
        "Leases",
        "Payments",
        "Maintenance",
        "Complaints",
        "Reports",
    },
    "front-desk": {
        "Dashboard",
        "Tenants",
        "Apartments",
        "Leases",
        "Complaints",
    },
    "finance": {"Dashboard", "Payments", "Reports"},
    "maintenance": {"Dashboard", "Apartments", "Maintenance"},
}

LOCATION_SCOPED_ROLES = {"front-desk", "maintenance", "manager"}
SCREEN_ORDER = [
    "Dashboard",
    "Tenants",
    "Apartments",
    "Leases",
    "Payments",
    "Maintenance",
    "Complaints",
    "Reports",
    "User Management",
    "Audit Logs",
]


def _normalize_role(role_code: str) -> str:
    mapping = {
        "ADMIN": "admin",
        "MANAGER": "manager",
        "FRONT_DESK": "front-desk",
        "FINANCE_MANAGER": "finance",
        "MAINTENANCE_STAFF": "maintenance",
    }
    return mapping.get(role_code, role_code.lower())


class AuthService:
    def login(self, username: str, password: str) -> SessionUser | None:
        if not username or not password:
            return None

        with get_session() as session:
            row = session.execute(
                text(
                    "SELECT a.id AS account_id, a.username, a.password_hash, a.status, a.last_login_at, "
                    "o.id AS office_id, o.name AS office_name, adr.city AS city_name, r.code AS role_code "
                    "FROM account a "
                    "LEFT JOIN employee_account ea ON ea.account_id = a.id "
                    "LEFT JOIN employee e ON e.id = ea.employee_id "
                    "LEFT JOIN employee_role_assignment era ON era.employee_id = e.id "
                    "LEFT JOIN role r ON r.id = era.role_id "
                    "LEFT JOIN office o ON o.id = e.office_id "
                    "LEFT JOIN address adr ON adr.id = o.address_id "
                    "WHERE a.username = :username AND a.account_type = 'EMPLOYEE' "
                    "ORDER BY era.assigned_at DESC LIMIT 1"
                ),
                {"username": username},
            ).first()
            if row is None or str(row.status) != "ACTIVE":
                return None
            if not verify_password(password, str(row.password_hash)):
                return None

            now_utc = datetime.now(timezone.utc)
            session.execute(
                text("UPDATE account SET last_login_at = :last_login_at WHERE id = :account_id"),
                {"last_login_at": now_utc, "account_id": int(row.account_id)},
            )

            auth_user = SessionUser(
                id=int(row.account_id),
                username=str(row.username),
                role=_normalize_role(str(row.role_code or "")),
                office_id=int(row.office_id) if row.office_id is not None else None,
                office_name=str(row.office_name) if row.office_name is not None else None,
                city_name=str(row.city_name) if row.city_name is not None else None,
                logged_in_at=now_utc,
            )
            session_state.set_current_user(auth_user)
            return auth_user

    def logout(self) -> None:
        session_state.clear()

    def get_current_user(self) -> SessionUser | None:
        return session_state.get_current_user()

    def get_allowed_screens(self, user: SessionUser) -> list[str]:
        allowed = ROLE_SCREEN_PERMISSIONS.get(user.role, set())
        return [screen for screen in SCREEN_ORDER if screen in allowed]

    def can_access_screen(self, user: SessionUser, screen: str, target_office_id: int | None = None) -> bool:
        if screen not in ROLE_SCREEN_PERMISSIONS.get(user.role, set()):
            return False
        if user.role not in LOCATION_SCOPED_ROLES:
            return True
        if target_office_id is None:
            return True
        return user.office_id == target_office_id
