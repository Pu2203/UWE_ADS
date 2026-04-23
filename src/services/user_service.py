"""Author: Quang - 25037726"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import re

from sqlalchemy.exc import IntegrityError

from src.core.exceptions import NotFoundError
from src.core.exceptions import OperationNotAllowedError
from src.core.exceptions import ValidationError
from src.core.security import generate_temporary_password
from src.core.security import hash_password
from src.core.session_state import session_state
from src.database.session_manager import get_session
from src.repositories.user_repository import ManagedUserRecord
from src.repositories.user_repository import OfficeDetailRecord
from src.repositories.user_repository import OfficeOptionRecord
from src.repositories.user_repository import PasswordResetRequestRecord
from src.repositories.user_repository import RoleOptionRecord
from src.repositories.user_repository import UserRepository
from src.services.audit_service import write_audit_log


@dataclass
class ManagedUserRow:
    account_id: int
    employee_id: int
    username: str
    account_status: str
    first_name: str
    last_name: str
    personal_email: str | None
    business_email: str | None
    phone: str | None
    employment_status: str
    office_id: int
    office_name: str
    city_name: str | None
    role_code: str | None
    role_name: str | None
    password_reset_status: str | None
    password_reset_requested_at: object | None
    password_reset_expires_at: object | None

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}".strip()

    @property
    def office_label(self) -> str:
        if self.city_name:
            return f"{self.office_name} ({self.city_name})"
        return self.office_name

    @property
    def personal_email_label(self) -> str:
        return self.personal_email or "—"

    @property
    def business_email_label(self) -> str:
        return self.business_email or "Pending role assignment"

    @property
    def password_reset_status_label(self) -> str:
        return self.password_reset_status or "—"

    @property
    def password_reset_requested_at_label(self) -> str:
        if self.password_reset_requested_at is None:
            return "—"
        if hasattr(self.password_reset_requested_at, "strftime"):
            return self.password_reset_requested_at.strftime("%Y-%m-%d %H:%M")
        return str(self.password_reset_requested_at)

    @property
    def has_pending_password_reset(self) -> bool:
        return (self.password_reset_status or "").upper() == "PENDING"

    @property
    def is_approved(self) -> bool:
        return self.account_status.strip().upper() == "ACTIVE"

    @property
    def needs_approval(self) -> bool:
        return not self.is_approved


@dataclass
class OfficeOptionRow:
    id: int
    label: str


@dataclass
class OfficeCreateData:
    office_name: str
    city_name: str
    line1: str | None = None
    postcode: str | None = None
    phone: str | None = None
    email: str | None = None


@dataclass
class OfficeDetailRow:
    id: int
    office_name: str
    city_name: str
    line1: str
    postcode: str
    phone: str | None
    email: str | None
    is_active: bool

    @property
    def label(self) -> str:
        return f"{self.office_name} ({self.city_name})" if self.city_name else self.office_name


@dataclass
class OfficeUpdateData:
    office_id: int
    office_name: str
    city_name: str
    line1: str
    postcode: str
    phone: str | None
    email: str | None
    is_active: bool


@dataclass
class RoleOptionRow:
    code: str
    name: str


@dataclass
class PasswordResetRequestRow:
    account_id: int
    username: str
    business_email: str | None
    request_status: str | None
    requested_at: object | None
    expires_at: object | None


@dataclass
class UserProfileUpdateData:
    account_id: int
    first_name: str
    last_name: str
    personal_email: str | None
    phone: str | None
    employment_status: str
    office_id: int


class UserService:
    MANAGE_ROLES = {"admin", "manager"}
    OFFICE_UPDATE_ROLES = {"manager"}
    EMPLOYMENT_STATUSES = {"ACTIVE", "SUSPENDED", "LEFT"}
    ACCOUNT_STATUSES = {"ACTIVE", "LOCKED", "DISABLED"}
    ROLE_EMAIL_PREFIXES = {
        "ADMIN": "admin",
        "MANAGER": "manager",
        "FRONT_DESK": "frontdesk",
        "FINANCE": "finance",
        "MAINTENANCE": "maintenance",
    }

    def _ensure_manage_access(self, actor_role: str) -> None:
        if (actor_role or "").strip().lower() not in self.MANAGE_ROLES:
            raise OperationNotAllowedError("Only Admin and Manager can manage users.")

    def _ensure_office_update_access(self, actor_role: str) -> None:
        if (actor_role or "").strip().lower() not in self.OFFICE_UPDATE_ROLES:
            raise OperationNotAllowedError("Only Manager can update office details.")

    @staticmethod
    def _resolve_admin_scope_office_id(actor_role: str, actor_office_id: int | None) -> int | None:
        normalized_actor = (actor_role or "").strip().lower()
        if normalized_actor != "admin":
            return None
        if actor_office_id is None:
            raise OperationNotAllowedError(
                "Your admin account is not linked to an office. Please contact Manager."
            )
        return int(actor_office_id)

    def list_users(self, actor_role: str, actor_office_id: int | None = None) -> list[ManagedUserRow]:
        self._ensure_manage_access(actor_role)
        scope_office_id = self._resolve_admin_scope_office_id(
            actor_role=actor_role,
            actor_office_id=actor_office_id,
        )
        with get_session() as session:
            repo = UserRepository(session)
            repo.expire_password_reset_requests(now_utc=datetime.now(timezone.utc))
            rows = repo.list_users(office_id=scope_office_id)
            return [self._to_user_row(item) for item in rows]

    def get_user(
        self,
        actor_role: str,
        account_id: int,
        actor_office_id: int | None = None,
    ) -> ManagedUserRow:
        self._ensure_manage_access(actor_role)
        scope_office_id = self._resolve_admin_scope_office_id(
            actor_role=actor_role,
            actor_office_id=actor_office_id,
        )
        with get_session() as session:
            repo = UserRepository(session)
            repo.expire_password_reset_requests(now_utc=datetime.now(timezone.utc))
            row = repo.get_user(account_id, office_id=scope_office_id)
            if row is None:
                raise NotFoundError("User not found.")
            return self._to_user_row(row)

    def list_offices(self, actor_role: str, actor_office_id: int | None = None) -> list[OfficeOptionRow]:
        self._ensure_manage_access(actor_role)
        scope_office_id = self._resolve_admin_scope_office_id(
            actor_role=actor_role,
            actor_office_id=actor_office_id,
        )
        with get_session() as session:
            repo = UserRepository(session)
            return [
                OfficeOptionRow(id=item.id, label=item.label)
                for item in repo.list_offices(office_id=scope_office_id)
            ]

    def list_roles(self, actor_role: str) -> list[RoleOptionRow]:
        self._ensure_manage_access(actor_role)
        with get_session() as session:
            repo = UserRepository(session)
            options = [self._to_role_option_row(item) for item in repo.list_roles()]
            return self._filter_assignable_roles(actor_role=actor_role, options=options)

    def update_user_profile(
        self,
        actor_role: str,
        data: UserProfileUpdateData,
        actor_office_id: int | None = None,
    ) -> None:
        self._ensure_manage_access(actor_role)
        scope_office_id = self._resolve_admin_scope_office_id(
            actor_role=actor_role,
            actor_office_id=actor_office_id,
        )
        first_name = data.first_name.strip()
        last_name = data.last_name.strip()
        personal_email = (data.personal_email or "").strip().lower() or None
        if not first_name:
            raise ValidationError("First name is required.")
        if not last_name:
            raise ValidationError("Last name is required.")
        if data.employment_status not in self.EMPLOYMENT_STATUSES:
            allowed = ", ".join(sorted(self.EMPLOYMENT_STATUSES))
            raise ValidationError(f"Employment status must be one of: {allowed}")
        if scope_office_id is not None and int(data.office_id) != scope_office_id:
            raise OperationNotAllowedError("Admin can only assign users to their own office.")

        with get_session() as session:
            repo = UserRepository(session)
            target = repo.get_user(data.account_id, office_id=scope_office_id)
            if target is None:
                raise NotFoundError("User not found.")
            if personal_email and repo.personal_email_exists(
                personal_email=personal_email,
                exclude_account_id=data.account_id,
            ):
                raise ValidationError("Personal email already exists.")
            updated = repo.update_user_profile(
                account_id=data.account_id,
                first_name=first_name,
                last_name=last_name,
                personal_email=personal_email,
                phone=(data.phone or "").strip() or None,
                employment_status=data.employment_status,
                office_id=data.office_id,
            )
            if not updated:
                raise NotFoundError("User not found.")

    def assign_role(
        self,
        actor_role: str,
        account_id: int,
        role_code: str,
        actor_office_id: int | None = None,
    ) -> str:
        self._ensure_manage_access(actor_role)
        scope_office_id = self._resolve_admin_scope_office_id(
            actor_role=actor_role,
            actor_office_id=actor_office_id,
        )
        normalized_role = role_code.strip().upper()
        normalized_actor = actor_role.strip().lower()
        if not normalized_role:
            raise ValidationError("Role is required.")

        if normalized_role == "ADMIN" and normalized_actor != "manager":
            raise OperationNotAllowedError("Only Manager can assign Admin role.")
        if normalized_role == "MANAGER" and normalized_actor == "admin":
            raise OperationNotAllowedError("Admin cannot assign Manager role.")

        with get_session() as session:
            repo = UserRepository(session)
            target = repo.get_user(account_id, office_id=scope_office_id)
            if target is None:
                raise NotFoundError("User not found.")
            role_id = repo.get_role_id(normalized_role)
            if role_id is None:
                raise NotFoundError(f"Role '{normalized_role}' not found.")
            employee_details = repo.get_employee_id_and_office(account_id)
            if employee_details is None:
                raise NotFoundError("User not found.")
            employee_id, office_id = employee_details
            repo.assign_role(employee_id=employee_id, role_id=role_id, office_id=office_id)
            business_email = self._generate_business_email(
                repo=repo,
                role_code=normalized_role,
                last_name=target.last_name,
                city_name=target.city_name,
                employee_id=employee_id,
                role_id=role_id,
            )
            updated = repo.update_business_email(
                employee_id=employee_id,
                business_email=business_email,
            )
            if not updated:
                raise NotFoundError("User not found.")
            return business_email

    def approve_account(
        self,
        actor_role: str,
        account_id: int,
        actor_office_id: int | None = None,
    ) -> None:
        self._ensure_manage_access(actor_role)
        scope_office_id = self._resolve_admin_scope_office_id(
            actor_role=actor_role,
            actor_office_id=actor_office_id,
        )
        with get_session() as session:
            repo = UserRepository(session)
            target = repo.get_user(account_id, office_id=scope_office_id)
            if target is None:
                raise NotFoundError("User not found.")
            current_status = repo.get_account_status(account_id)
            if current_status is None:
                raise NotFoundError("User not found.")
            if current_status == "ACTIVE":
                raise OperationNotAllowedError("This account is already active.")
            if current_status not in self.ACCOUNT_STATUSES:
                raise ValidationError("Invalid account status.")
            updated = repo.update_account_status(account_id=account_id, status="ACTIVE")
            if not updated:
                raise NotFoundError("User not found.")

    def issue_temporary_password(
        self,
        actor_role: str,
        account_id: int,
        actor_office_id: int | None = None,
    ) -> str:
        self._ensure_manage_access(actor_role)
        scope_office_id = self._resolve_admin_scope_office_id(
            actor_role=actor_role,
            actor_office_id=actor_office_id,
        )
        now_utc = datetime.now(timezone.utc)

        with get_session() as session:
            repo = UserRepository(session)
            repo.expire_password_reset_requests(now_utc=now_utc)
            target = repo.get_user(account_id, office_id=scope_office_id)
            if target is None:
                raise NotFoundError("User not found.")

            latest_request = repo.get_latest_password_reset_request(account_id=account_id)
            if latest_request is None or latest_request.status != "PENDING":
                raise OperationNotAllowedError("No pending password reset request exists for this user.")

            temporary_password = generate_temporary_password()
            password_hash = hash_password(temporary_password)
            updated = repo.update_account_password(account_id=account_id, password_hash=password_hash)
            if not updated:
                raise NotFoundError("User not found.")

            marked_used = repo.mark_password_reset_request_used(
                request_id=latest_request.id,
                used_at=now_utc,
            )
            if not marked_used:
                raise NotFoundError("Password reset request not found.")
            repo.cancel_other_password_reset_requests(
                account_id=account_id,
                exclude_request_id=latest_request.id,
            )

            actor = session_state.get_current_user()
            audit_account_id = int(actor.id) if actor is not None else int(account_id)
            audit_office_id = actor.office_id if actor is not None else target.office_id
            write_audit_log(
                session=session,
                account_id=audit_account_id,
                office_id=int(audit_office_id) if audit_office_id is not None else None,
                action_type="TEMP_PASSWORD_ISSUED",
                entity_type="account",
                entity_id=int(account_id),
                description=f"Temporary password issued for account '{target.username}'.",
                status="USED",
            )
            return temporary_password

    def delete_account(
        self,
        actor_role: str,
        account_id: int,
        actor_office_id: int | None = None,
    ) -> None:
        self._ensure_manage_access(actor_role)
        scope_office_id = self._resolve_admin_scope_office_id(
            actor_role=actor_role,
            actor_office_id=actor_office_id,
        )
        actor = session_state.get_current_user()
        if actor is not None and int(actor.id) == int(account_id):
            raise OperationNotAllowedError("You cannot delete your own account.")

        with get_session() as session:
            repo = UserRepository(session)
            target = repo.get_user(account_id, office_id=scope_office_id)
            if target is None:
                raise NotFoundError("User not found.")
            try:
                deleted = repo.delete_account(
                    account_id=account_id,
                    employee_id=target.employee_id,
                )
            except IntegrityError as exc:
                raise OperationNotAllowedError(
                    "This account cannot be deleted because it is linked to other records."
                ) from exc
            if not deleted:
                raise NotFoundError("User not found.")

            audit_account_id = int(actor.id) if actor is not None else int(account_id)
            audit_office_id = actor.office_id if actor is not None else target.office_id
            write_audit_log(
                session=session,
                account_id=audit_account_id,
                office_id=int(audit_office_id) if audit_office_id is not None else None,
                action_type="ACCOUNT_DELETED",
                entity_type="account",
                entity_id=int(account_id),
                description=f"Deleted account '{target.username}'.",
                status="DELETED",
            )

    def add_office(self, actor_role: str, data: OfficeCreateData) -> OfficeOptionRow:
        self._ensure_manage_access(actor_role)
        office_name = data.office_name.strip()
        city_name = data.city_name.strip()
        if not office_name:
            raise ValidationError("Office name is required.")
        if not city_name:
            raise ValidationError("City is required.")

        line1 = (data.line1 or "").strip() or f"{office_name} HQ"
        postcode = (data.postcode or "").strip() or "N/A"
        phone = (data.phone or "").strip() or None
        email = (data.email or "").strip() or None

        with get_session() as session:
            repo = UserRepository(session)
            if repo.office_exists(office_name):
                raise ValidationError(f"Office '{office_name}' already exists.")
            office_id = repo.create_office(
                office_name=office_name,
                city_name=city_name,
                line1=line1,
                postcode=postcode,
                phone=phone,
                email=email,
            )
            label = f"{office_name} ({city_name})"
            return OfficeOptionRow(id=office_id, label=label)

    def list_office_details(self, actor_role: str) -> list[OfficeDetailRow]:
        self._ensure_office_update_access(actor_role)
        with get_session() as session:
            repo = UserRepository(session)
            return [self._to_office_detail_row(item) for item in repo.list_office_details()]

    def update_office(self, actor_role: str, data: OfficeUpdateData) -> None:
        self._ensure_office_update_access(actor_role)
        office_name = data.office_name.strip()
        city_name = data.city_name.strip()
        line1 = data.line1.strip()
        postcode = data.postcode.strip()
        phone = (data.phone or "").strip() or None
        email = (data.email or "").strip() or None

        if not office_name:
            raise ValidationError("Office name is required.")
        if not city_name:
            raise ValidationError("City is required.")
        if not line1:
            raise ValidationError("Address line 1 is required.")
        if not postcode:
            raise ValidationError("Postcode is required.")

        with get_session() as session:
            repo = UserRepository(session)
            if repo.office_exists(office_name, exclude_office_id=int(data.office_id)):
                raise ValidationError(f"Office '{office_name}' already exists.")
            updated = repo.update_office_details(
                office_id=int(data.office_id),
                office_name=office_name,
                city_name=city_name,
                line1=line1,
                postcode=postcode,
                phone=phone,
                email=email,
                is_active=bool(data.is_active),
            )
            if not updated:
                raise NotFoundError("Office not found.")

    @staticmethod
    def _to_user_row(row: ManagedUserRecord) -> ManagedUserRow:
        return ManagedUserRow(
            account_id=row.account_id,
            employee_id=row.employee_id,
            username=row.username,
            account_status=row.account_status,
            first_name=row.first_name,
            last_name=row.last_name,
            personal_email=row.personal_email,
            business_email=row.business_email,
            phone=row.phone,
            employment_status=row.employment_status,
            office_id=row.office_id,
            office_name=row.office_name,
            city_name=row.city_name,
            role_code=row.role_code,
            role_name=row.role_name,
            password_reset_status=row.password_reset_status,
            password_reset_requested_at=row.password_reset_requested_at,
            password_reset_expires_at=row.password_reset_expires_at,
        )

    @staticmethod
    def _to_password_reset_request_row(
        user: ManagedUserRow,
        request: PasswordResetRequestRecord | None,
    ) -> PasswordResetRequestRow:
        return PasswordResetRequestRow(
            account_id=user.account_id,
            username=user.username,
            business_email=user.business_email,
            request_status=request.status if request is not None else None,
            requested_at=request.requested_at if request is not None else None,
            expires_at=request.expires_at if request is not None else None,
        )

    @staticmethod
    def _to_role_option_row(row: RoleOptionRecord) -> RoleOptionRow:
        return RoleOptionRow(code=row.code, name=row.name)

    @staticmethod
    def _to_office_detail_row(row: OfficeDetailRecord) -> OfficeDetailRow:
        return OfficeDetailRow(
            id=row.id,
            office_name=row.office_name,
            city_name=row.city_name,
            line1=row.line1,
            postcode=row.postcode,
            phone=row.phone,
            email=row.email,
            is_active=row.is_active,
        )

    @staticmethod
    def _filter_assignable_roles(actor_role: str, options: list[RoleOptionRow]) -> list[RoleOptionRow]:
        normalized_actor = (actor_role or "").strip().lower()
        filtered = options
        if normalized_actor != "manager":
            filtered = [item for item in filtered if item.code != "ADMIN"]
        if normalized_actor == "admin":
            filtered = [item for item in filtered if item.code != "MANAGER"]
        return filtered

    def _generate_business_email(
        self,
        repo: UserRepository,
        role_code: str,
        last_name: str,
        city_name: str | None,
        employee_id: int,
        role_id: int,
    ) -> str:
        role_prefix = self.ROLE_EMAIL_PREFIXES.get(role_code.strip().upper(), role_code.strip().lower())
        normalized_last_name = re.sub(r"[^a-z0-9]+", "", last_name.strip().lower())
        if not normalized_last_name:
            normalized_last_name = "user"
        city_token = self._normalize_business_email_city(city_name)
        existing_emails = repo.list_role_business_emails(
            role_id=role_id,
            exclude_employee_id=employee_id,
        )
        next_number = self._next_role_email_number(role_prefix=role_prefix, emails=existing_emails)
        return f"{role_prefix}{next_number}.{normalized_last_name}@paragon{city_token}.com"

    @staticmethod
    def _next_role_email_number(role_prefix: str, emails: list[str]) -> int:
        pattern = re.compile(rf"^{re.escape(role_prefix)}(\d+)\..+@paragon(?:[a-z0-9]+)?\.com$")
        max_number = 0
        for email in emails:
            match = pattern.match(email.strip().lower())
            if match is None:
                continue
            max_number = max(max_number, int(match.group(1)))
        return max_number + 1

    @staticmethod
    def _normalize_business_email_city(city_name: str | None) -> str:
        parts = re.findall(r"[A-Za-z0-9]+", (city_name or "").strip())
        if not parts:
            return "Office"
        return "".join(part[:1].upper() + part[1:].lower() for part in parts)
