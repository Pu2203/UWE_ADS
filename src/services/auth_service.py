"""Author: Quang - 25037726"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from datetime import datetime, timezone
from datetime import timedelta
import re

from sqlalchemy import text

from src.core.exceptions import DuplicateError
from src.core.exceptions import NotFoundError
from src.core.exceptions import ValidationError
from src.core.security import encode_ni_number
from src.core.security import generate_token_hash
from src.core.security import hash_ni_number
from src.core.security import hash_password
from src.core.security import verify_password
from src.core.session_state import SessionUser
from src.core.session_state import session_state
from src.core.validators import validate_date_of_birth
from src.core.validators import validate_ni_number
from src.database.session_manager import get_session
from src.services.audit_service import write_audit_log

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
    personal_email: str | None
    business_email: str | None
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
    password: str
    first_name: str
    last_name: str
    dob: date
    office_id: int
    personal_email: str | None = None
    ni_number: str | None = None
    phone: str | None = None


@dataclass(frozen=True)
class RegisteredAccountResult:
    account_id: int
    username: str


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

    def request_password_reset(self, username: str, email: str) -> None:
        normalized_username = username.strip()
        normalized_email = email.strip().lower()
        if not normalized_username:
            raise ValidationError("Username is required.")
        if not normalized_email:
            raise ValidationError("Email is required.")

        now_utc = datetime.now(timezone.utc)
        expires_at = now_utc + timedelta(hours=24)

        with get_session() as session:
            self._expire_password_reset_requests(session=session, now_utc=now_utc)
            row = session.execute(
                text(
                    "SELECT a.id AS account_id, a.status, e.office_id "
                    "FROM account a "
                    "JOIN employee_account ea ON ea.account_id = a.id "
                    "JOIN employee e ON e.id = ea.employee_id "
                    "WHERE a.username = :username "
                    "AND LOWER(e.business_email) = :email "
                    "AND a.account_type = 'EMPLOYEE' "
                    "LIMIT 1"
                ),
                {"username": normalized_username, "email": normalized_email},
            ).first()
            if row is None or str(row.status) == "DISABLED":
                return

            pending_request = session.execute(
                text(
                    "SELECT id "
                    "FROM password_reset_request "
                    "WHERE account_id = :account_id "
                    "AND status = 'PENDING' "
                    "AND used_at IS NULL "
                    "AND expires_at > :now_utc "
                    "ORDER BY requested_at DESC, id DESC "
                    "LIMIT 1"
                ),
                {"account_id": int(row.account_id), "now_utc": now_utc},
            ).first()
            if pending_request is not None:
                return

            session.execute(
                text(
                    "INSERT INTO password_reset_request (account_id, token_hash, expires_at) "
                    "VALUES (:account_id, :token_hash, :expires_at)"
                ),
                {
                    "account_id": int(row.account_id),
                    "token_hash": generate_token_hash(),
                    "expires_at": expires_at,
                },
            )
            request_id = int(session.execute(text("SELECT LAST_INSERT_ID() AS id")).scalar_one())
            write_audit_log(
                session=session,
                account_id=int(row.account_id),
                office_id=int(row.office_id) if row.office_id is not None else None,
                action_type="PASSWORD_RESET_REQUESTED",
                entity_type="password_reset_request",
                entity_id=request_id,
                description="Password reset request submitted from login screen.",
                status="PENDING",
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
                    "SELECT a.username, e.first_name, e.last_name, e.personal_email, e.business_email, "
                    "e.phone, e.dob, e.employment_status "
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
                personal_email=(
                    str(base.personal_email) if base.personal_email is not None else None
                ),
                business_email=(
                    str(base.business_email) if base.business_email is not None else None
                ),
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

    def register_account(self, data: RegisterAccountData) -> RegisteredAccountResult:
        password = data.password
        first_name = data.first_name.strip()
        last_name = data.last_name.strip()
        personal_email = (data.personal_email or "").strip().lower()
        ni_number = (data.ni_number or "").strip().upper().replace(" ", "")
        phone = (data.phone or "").strip() or None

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
        if not personal_email:
            raise ValidationError("Personal email is required.")
        if not ni_number:
            raise ValidationError("NI number is required.")
        if len(password) < 8:
            raise ValidationError("Password must be at least 8 characters.")

        dob = validate_date_of_birth(data.dob)
        validate_ni_number(ni_number)
        ni_hash = hash_ni_number(ni_number)
        ni_cipher = encode_ni_number(ni_number)

        with get_session() as session:
            office = session.execute(
                text("SELECT id FROM office WHERE id = :office_id AND is_active = TRUE LIMIT 1"),
                {"office_id": data.office_id},
            ).first()
            if office is None:
                raise NotFoundError("Selected office was not found.")

            existing_email = session.execute(
                text("SELECT 1 FROM employee WHERE LOWER(personal_email) = :personal_email LIMIT 1"),
                {"personal_email": personal_email},
            ).first()
            if existing_email is not None:
                raise DuplicateError("Personal email already exists.")

            existing_ni = session.execute(
                text("SELECT 1 FROM employee WHERE ni_hash = :ni_hash LIMIT 1"),
                {"ni_hash": ni_hash},
            ).first()
            if existing_ni is not None:
                raise DuplicateError("NI number already exists.")

            username = self._generate_registration_username(
                session=session,
                first_name=first_name,
                last_name=last_name,
            )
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
            session.execute(
                text(
                    "INSERT INTO employee ("
                    "office_id, employee_code, first_name, last_name, personal_email, business_email, "
                    "phone, ni_cipher, ni_hash, employment_status, dob, hired_at"
                    ") VALUES ("
                    ":office_id, :employee_code, :first_name, :last_name, :personal_email, NULL, "
                    ":phone, :ni_cipher, :ni_hash, 'ACTIVE', :dob, CURRENT_DATE"
                    ")"
                ),
                {
                    "office_id": data.office_id,
                    "employee_code": employee_code,
                    "first_name": first_name,
                    "last_name": last_name,
                    "personal_email": personal_email,
                    "phone": phone,
                    "ni_cipher": ni_cipher,
                    "ni_hash": ni_hash,
                    "dob": dob,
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

            return RegisteredAccountResult(account_id=account_id, username=username)

    @staticmethod
    def _generate_employee_code(session: object) -> str:
        row = session.execute(text("SELECT COALESCE(MAX(id), 0) + 1 AS next_id FROM employee")).first()
        next_id = int(row.next_id) if row is not None else 1
        return f"EMP-REG-{next_id:06d}"

    @staticmethod
    def _generate_registration_username(session: object, first_name: str, last_name: str) -> str:
        first_name_parts = re.findall(r"[a-z0-9]+", first_name.strip().lower())
        last_name_token = re.sub(r"[^a-z0-9]+", "", last_name.strip().lower())
        prefix = "".join(part[0] for part in first_name_parts if part) or "u"
        if not last_name_token:
            last_name_token = "user"

        rows = session.execute(
            text(
                "SELECT username "
                "FROM account "
                "WHERE username LIKE :username_like"
            ),
            {"username_like": f"{prefix}%"},
        ).all()

        pattern = re.compile(rf"^{re.escape(prefix)}(\d+)-[a-z0-9]+$")
        max_number = 0
        for row in rows:
            username = str(row.username or "").strip().lower()
            match = pattern.match(username)
            if match is None:
                continue
            max_number = max(max_number, int(match.group(1)))
        next_number = max_number + 1
        return f"{prefix}{next_number}-{last_name_token}"

    @staticmethod
    def _expire_password_reset_requests(session: object, now_utc: datetime) -> None:
        session.execute(
            text(
                "UPDATE password_reset_request "
                "SET status = 'EXPIRED' "
                "WHERE status = 'PENDING' "
                "AND used_at IS NULL "
                "AND expires_at <= :now_utc"
            ),
            {"now_utc": now_utc},
        )
