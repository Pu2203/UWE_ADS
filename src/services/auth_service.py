from __future__ import annotations

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import joinedload

from src.core.security import verify_password
from src.core.session_state import SessionUser
from src.core.session_state import session_state
from src.database.session_manager import get_session
from src.models import Office
from src.models import User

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
class AuthService:
    def login(self, username: str, password: str) -> SessionUser | None:
        if not username or not password:
            return None

        with get_session() as session:
            user = session.scalar(
                select(User)
                .options(joinedload(User.role), joinedload(User.office).joinedload(Office.city))
                .where(User.username == username)
            )
            if user is None or not user.is_active:
                return None
            if not verify_password(password, user.password_hash):
                return None

            user.last_login_at = datetime.utcnow()
            session.flush()

            auth_user = SessionUser(
                id=user.id,
                username=user.username,
                role=user.role.name if user.role else "",
                office_id=user.office_id,
                office_name=user.office.name if user.office else None,
                city_name=user.office.city.name if user.office and user.office.city else None,
                logged_in_at=datetime.utcnow(),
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
