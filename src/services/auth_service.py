from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from datetime import datetime, timezone

from sqlalchemy import text

from src.core.exceptions import DuplicateError
from src.core.exceptions import NotFoundError
from src.core.exceptions import ValidationError
from src.core.security import hash_password
from src.core.security import verify_password
from src.core.session_state import SessionUser
from src.core.session_state import session_state
from src.database.session_manager import get_session

ROLE_SCREEN_PERMISSIONS: dict[str, set[str]] = {
    "admin": {
        "Dashboard",
        "User Settings",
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
        "User Settings",
        "Tenants",
        "Apartments",
        "Leases",
        "Payments",
        "Maintenance",
        "Complaints",
        "Reports",
        "User Management",
    },
    "front-desk": {
        "Dashboard",
        "User Settings",
        "Tenants",
        "Apartments",
        "Leases",
        "Complaints",
    },
    "finance": {"Dashboard", "User Settings", "Payments", "Reports"},
    "maintenance": {"Dashboard", "User Settings", "Apartments", "Maintenance"},
}

LOCATION_SCOPED_ROLES = {"front-desk", "maintenance", "finance"}
SCREEN_ORDER = [
    "Dashboard",
    "User Settings",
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


@dataclass(frozen=True)
class UserSettingsProfile:
    username: str
    first_name: str | None
    last_name: str | None
    email: str | None
    phone: str | None
    roles: list[str]
    dob: object | None
    employment_status: str | None


@dataclass(frozen=True)
class RegistrationOfficeOption:
    id: int
    label: str


@dataclass(frozen=True)
class RegisterAccountData:
    username: str
    password: str
    first_name: str
    last_name: str
    dob: date
    office_id: int
    email: str | None = None
    phone: str | None = None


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

    def change_password(self, account_id: int, current_password: str, new_password: str) -> None:
        if not current_password:
            raise ValidationError("Current password is required.")
        if not new_password:
            raise ValidationError("New password is required.")
        if len(new_password) < 8:
            raise ValidationError("New password must be at least 8 characters.")
        if current_password == new_password:
            raise ValidationError("New password must be different from current password.")

        with get_session() as session:
            account_row = session.execute(
                text(
                    "SELECT password_hash "
                    "FROM account "
                    "WHERE id = :account_id AND account_type = 'EMPLOYEE' "
                    "LIMIT 1"
                ),
                {"account_id": account_id},
            ).first()

            if account_row is None:
                raise NotFoundError("User account not found.")

            stored_hash = str(account_row.password_hash or "")
            if not verify_password(current_password, stored_hash):
                raise ValidationError("Current password is incorrect.")

            new_password_hash = hash_password(new_password)
            session.execute(
                text("UPDATE account SET password_hash = :password_hash WHERE id = :account_id"),
                {"password_hash": new_password_hash, "account_id": account_id},
            )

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

    def get_user_settings_profile(self, account_id: int) -> UserSettingsProfile | None:
        with get_session() as session:
            base = session.execute(
                text(
                    "SELECT a.username, e.first_name, e.last_name, e.email, e.phone, e.dob, e.employment_status "
                    "FROM account a "
                    "LEFT JOIN employee_account ea ON ea.account_id = a.id "
                    "LEFT JOIN employee e ON e.id = ea.employee_id "
                    "WHERE a.id = :account_id "
                    "LIMIT 1"
                ),
                {"account_id": account_id},
            ).first()
            if base is None:
                return None

            role_rows = session.execute(
                text(
                    "SELECT r.name AS role_name "
                    "FROM employee_account ea "
                    "JOIN employee_role_assignment era ON era.employee_id = ea.employee_id "
                    "JOIN role r ON r.id = era.role_id "
                    "WHERE ea.account_id = :account_id "
                    "ORDER BY era.assigned_at DESC, era.id DESC "
                    "LIMIT 1"
                ),
                {"account_id": account_id},
            ).all()

            return UserSettingsProfile(
                username=str(base.username),
                first_name=str(base.first_name) if base.first_name is not None else None,
                last_name=str(base.last_name) if base.last_name is not None else None,
                email=str(base.email) if base.email is not None else None,
                phone=str(base.phone) if base.phone is not None else None,
                roles=[str(row.role_name) for row in role_rows],
                dob=base.dob,
                employment_status=(
                    str(base.employment_status) if base.employment_status is not None else None
                ),
            )

    def list_registration_offices(self) -> list[RegistrationOfficeOption]:
        with get_session() as session:
            rows = session.execute(
                text(
                    "SELECT o.id, o.name AS office_name, adr.city AS city_name "
                    "FROM office o "
                    "LEFT JOIN address adr ON adr.id = o.address_id "
                    "WHERE o.is_active = TRUE "
                    "ORDER BY o.name, adr.city"
                )
            ).all()
            return [
                RegistrationOfficeOption(
                    id=int(row.id),
                    label=(
                        f"{row.office_name} ({row.city_name})"
                        if row.city_name is not None
                        else str(row.office_name)
                    ),
                )
                for row in rows
            ]

    def register_account(self, data: RegisterAccountData) -> int:
        username = data.username.strip()
        password = data.password
        first_name = data.first_name.strip()
        last_name = data.last_name.strip()
        email = (data.email or "").strip()
        phone = (data.phone or "").strip() or None

        if not username:
            raise ValidationError("Username is required.")
        if not password:
            raise ValidationError("Password is required.")
        if not first_name:
            raise ValidationError("First name is required.")
        if not last_name:
            raise ValidationError("Last name is required.")
        if data.dob is None:
            raise ValidationError("Date of birth is required.")
        if not data.office_id:
            raise ValidationError("Office is required.")
        if len(password) < 8:
            raise ValidationError("Password must be at least 8 characters.")

        with get_session() as session:
            existing_account = session.execute(
                text("SELECT 1 FROM account WHERE username = :username LIMIT 1"),
                {"username": username},
            ).first()
            if existing_account is not None:
                raise DuplicateError("Username already exists.")

            office = session.execute(
                text("SELECT id FROM office WHERE id = :office_id AND is_active = TRUE LIMIT 1"),
                {"office_id": data.office_id},
            ).first()
            if office is None:
                raise NotFoundError("Selected office was not found.")

            if email:
                existing_email = session.execute(
                    text("SELECT 1 FROM employee WHERE LOWER(email) = LOWER(:email) LIMIT 1"),
                    {"email": email},
                ).first()
                if existing_email is not None:
                    raise DuplicateError("Email already exists.")

            password_hash = hash_password(password)
            session.execute(
                text(
                    "INSERT INTO account (username, password_hash, account_type, status) "
                    "VALUES (:username, :password_hash, 'EMPLOYEE', 'DISABLED')"
                ),
                {"username": username, "password_hash": password_hash},
            )
            account_id = int(session.execute(text("SELECT LAST_INSERT_ID() AS id")).scalar_one())

            employee_code = self._generate_employee_code(session=session)
            safe_email = email or f"{username}@pending.local"
            session.execute(
                text(
                    "INSERT INTO employee ("
                    "office_id, employee_code, first_name, last_name, email, phone, employment_status, dob, hired_at"
                    ") VALUES ("
                    ":office_id, :employee_code, :first_name, :last_name, :email, :phone, 'ACTIVE', :dob, CURRENT_DATE"
                    ")"
                ),
                {
                    "office_id": data.office_id,
                    "employee_code": employee_code,
                    "first_name": first_name,
                    "last_name": last_name,
                    "email": safe_email,
                    "phone": phone,
                    "dob": data.dob,
                },
            )
            employee_id = int(session.execute(text("SELECT LAST_INSERT_ID() AS id")).scalar_one())

            session.execute(
                text(
                    "INSERT INTO employee_account (account_id, employee_id) "
                    "VALUES (:account_id, :employee_id)"
                ),
                {"account_id": account_id, "employee_id": employee_id},
            )

            role_id = session.execute(
                text("SELECT id FROM role WHERE code = 'FRONT_DESK' ORDER BY id LIMIT 1")
            ).scalar_one_or_none()
            if role_id is not None:
                session.execute(
                    text(
                        "INSERT INTO employee_role_assignment (employee_id, role_id, office_id) "
                        "VALUES (:employee_id, :role_id, :office_id)"
                    ),
                    {"employee_id": employee_id, "role_id": int(role_id), "office_id": int(data.office_id)},
                )

            return account_id

    @staticmethod
    def _generate_employee_code(session: object) -> str:
        row = session.execute(text("SELECT COALESCE(MAX(id), 0) + 1 AS next_id FROM employee")).first()
        next_id = int(row.next_id) if row is not None else 1
        return f"EMP-REG-{next_id:06d}"
