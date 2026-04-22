from __future__ import annotations

from dataclasses import dataclass

from src.core.exceptions import NotFoundError
from src.core.exceptions import OperationNotAllowedError
from src.core.exceptions import ValidationError
from src.database.session_manager import get_session
from src.repositories.user_repository import ManagedUserRecord
from src.repositories.user_repository import OfficeDetailRecord
from src.repositories.user_repository import OfficeOptionRecord
from src.repositories.user_repository import RoleOptionRecord
from src.repositories.user_repository import UserRepository


@dataclass
class ManagedUserRow:
    account_id: int
    employee_id: int
    username: str
    account_status: str
    first_name: str
    last_name: str
    email: str
    phone: str | None
    employment_status: str
    office_id: int
    office_name: str
    city_name: str | None
    role_code: str | None
    role_name: str | None

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}".strip()

    @property
    def office_label(self) -> str:
        if self.city_name:
            return f"{self.office_name} ({self.city_name})"
        return self.office_name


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
class UserProfileUpdateData:
    account_id: int
    first_name: str
    last_name: str
    email: str
    phone: str | None
    employment_status: str
    office_id: int


class UserService:
    MANAGE_ROLES = {"admin", "manager"}
    OFFICE_UPDATE_ROLES = {"manager"}
    EMPLOYMENT_STATUSES = {"ACTIVE", "SUSPENDED", "LEFT"}
    ACCOUNT_STATUSES = {"ACTIVE", "LOCKED", "DISABLED"}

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
        email = data.email.strip()
        if not first_name:
            raise ValidationError("First name is required.")
        if not last_name:
            raise ValidationError("Last name is required.")
        if not email:
            raise ValidationError("Email is required.")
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
            updated = repo.update_user_profile(
                account_id=data.account_id,
                first_name=first_name,
                last_name=last_name,
                email=email,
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
    ) -> None:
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
            email=row.email,
            phone=row.phone,
            employment_status=row.employment_status,
            office_id=row.office_id,
            office_name=row.office_name,
            city_name=row.city_name,
            role_code=row.role_code,
            role_name=row.role_name,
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
