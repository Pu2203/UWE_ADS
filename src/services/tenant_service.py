"""Complaint submission form dialog.
Author: Aceline - 24019399
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime

from src.core.exceptions import DuplicateError, NotFoundError, OperationNotAllowedError, ValidationError
from src.core.security import encode_ni_number, hash_ni_number
from src.core.validators import (
    validate_date_of_birth,
    validate_email,
    validate_ni_number,
    validate_phone,
    validate_required,
)
from src.database.session_manager import get_session
from src.repositories.tenant_repository import TenantRecord
from src.repositories.tenant_repository import TenantRepository


@dataclass
class TenantData:
    first_name: str
    last_name: str
    email: str
    phone: str
    ni_number: str | None = None
    dob: date | None = None
    occupation: str | None = None
    status: str = "ACTIVE"
    tenant_id: int | None = None
    created_by_employee_id: int | None = None
    created_at: datetime | None = None
    created_by_label: str | None = None
    lease_count: int = 0
    active_lease_count: int = 0
    complaint_count: int = 0
    payment_count: int = 0

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}".strip()


@dataclass
class TenantRow:
    id: int
    full_name: str
    email: str
    phone: str | None
    occupation: str | None
    status: str
    active_lease_count: int = 0
    complaint_count: int = 0


class TenantService:
    LOCATION_SCOPED_ROLES = {"front-desk", "maintenance", "finance"}
    MANAGE_ROLES = {"admin", "manager", "front-desk"}
    BLACKLIST_ROLES = {"admin", "manager"}
    ALLOWED_STATUSES = {"ACTIVE", "INACTIVE", "BLACKLISTED"}

    def _resolve_scope_office_id(
        self,
        user_role: str | None,
        user_office_id: int | None,
    ) -> int | None:
        role = (user_role or "").strip().lower()
        if role in self.LOCATION_SCOPED_ROLES:
            if user_office_id is None:
                raise OperationNotAllowedError(
                    "Your account is not linked to an office. Please contact Admin."
                )
            return int(user_office_id)
        return None

    def can_manage_tenants(self, role: str | None) -> bool:
        return (role or "").strip().lower() in self.MANAGE_ROLES

    def can_blacklist_tenants(self, role: str | None) -> bool:
        return (role or "").strip().lower() in self.BLACKLIST_ROLES

    def list_tenants(
        self,
        search: str | None = None,
        status: str | None = None,
        user_role: str | None = None,
        user_office_id: int | None = None,
    ) -> list[TenantRow]:
        scope_office_id = self._resolve_scope_office_id(user_role, user_office_id)
        normalized_status = self._normalize_status(status) if status else None
        with get_session() as session:
            repo = TenantRepository(session)
            rows = repo.list(
                search=(search or "").strip() or None,
                status=normalized_status,
                office_id=scope_office_id,
            )
            return [self._to_row(item) for item in rows]

    def search_tenants(
        self,
        name: str,
        user_role: str | None = None,
        user_office_id: int | None = None,
    ) -> list[TenantRow]:
        validate_required(name, "Search term")
        return self.list_tenants(
            search=name,
            user_role=user_role,
            user_office_id=user_office_id,
        )

    def get_tenant(
        self,
        tenant_id: int,
        user_role: str | None = None,
        user_office_id: int | None = None,
    ) -> TenantData:
        scope_office_id = self._resolve_scope_office_id(user_role, user_office_id)
        with get_session() as session:
            repo = TenantRepository(session)
            record = repo.get_by_id(tenant_id, office_id=scope_office_id)
            if record is None:
                raise NotFoundError(f"Tenant with ID {tenant_id} not found")
            return self._to_detail(record)

    def create_tenant(
        self,
        data: TenantData,
        user_role: str | None = None,
        user_office_id: int | None = None,
        creator_account_id: int | None = None,
    ) -> int:
        if not self.can_manage_tenants(user_role):
            raise OperationNotAllowedError("You are not allowed to create tenants.")

        payload = self._validate_data(data, require_ni=True)
        scope_office_id = self._resolve_scope_office_id(user_role, user_office_id)

        with get_session() as session:
            repo = TenantRepository(session)
            created_by_employee_id = data.created_by_employee_id
            if creator_account_id is not None:
                created_by_employee_id = repo.get_employee_id_by_account(
                    creator_account_id,
                    office_id=scope_office_id,
                )
            if created_by_employee_id is None:
                raise NotFoundError("Current account is not linked to an employee record.")
            if repo.email_exists(payload.email):
                raise DuplicateError(f"Tenant email '{payload.email}' already exists.")

            ni_hash = hash_ni_number(payload.ni_number or "")
            if repo.ni_hash_exists(ni_hash):
                raise DuplicateError("A tenant with this NI number already exists.")

            tenant_id = repo.create_tenant(
                created_by_employee_id=int(created_by_employee_id),
                status=payload.status,
            )
            repo.create_profile(
                tenant_id=tenant_id,
                first_name=payload.first_name,
                last_name=payload.last_name,
                email=payload.email,
                phone=payload.phone,
                ni_cipher=encode_ni_number(payload.ni_number or ""),
                ni_hash=ni_hash,
                dob=payload.dob,
                occupation=payload.occupation,
            )
            return tenant_id

    def register_tenant(
        self,
        first_name: str,
        last_name: str,
        email: str,
        phone: str,
        ni_number: str,
        created_by_employee_id: int,
        dob: str | date | None = None,
        occupation: str | None = None,
    ) -> dict[str, int]:
        payload = TenantData(
            first_name=first_name,
            last_name=last_name,
            email=email,
            phone=phone,
            ni_number=ni_number,
            created_by_employee_id=created_by_employee_id,
            dob=self._normalize_dob(dob),
            occupation=occupation,
        )
        tenant_id = self.create_tenant(
            payload,
            user_role="front-desk",
        )
        return {"tenant_id": tenant_id}

    def update_tenant(
        self,
        tenant_id: int,
        data: TenantData,
        user_role: str | None = None,
        user_office_id: int | None = None,
    ) -> None:
        if not self.can_manage_tenants(user_role):
            raise OperationNotAllowedError("You are not allowed to update tenants.")

        payload = self._validate_data(data, require_ni=False)
        if payload.status == "BLACKLISTED" and not self.can_blacklist_tenants(user_role):
            raise OperationNotAllowedError("Only Admin or Manager can blacklist tenants.")

        scope_office_id = self._resolve_scope_office_id(user_role, user_office_id)
        with get_session() as session:
            repo = TenantRepository(session)
            existing = repo.get_by_id(tenant_id, office_id=scope_office_id)
            if existing is None:
                raise NotFoundError(f"Tenant with ID {tenant_id} not found")
            if repo.email_exists(payload.email, exclude_tenant_id=tenant_id):
                raise DuplicateError(f"Tenant email '{payload.email}' already exists.")

            ni_cipher = None
            ni_hash = None
            if payload.ni_number:
                ni_hash = hash_ni_number(payload.ni_number)
                if repo.ni_hash_exists(ni_hash, exclude_tenant_id=tenant_id):
                    raise DuplicateError("A tenant with this NI number already exists.")
                ni_cipher = encode_ni_number(payload.ni_number)

            repo.update_profile(
                tenant_id=tenant_id,
                first_name=payload.first_name,
                last_name=payload.last_name,
                email=payload.email,
                phone=payload.phone,
                dob=payload.dob,
                occupation=payload.occupation,
                ni_cipher=ni_cipher,
                ni_hash=ni_hash,
            )
            if payload.status != existing.status:
                repo.update_status(tenant_id, payload.status)

    def update_contact_details(
        self,
        tenant_id: int,
        email: str | None = None,
        phone: str | None = None,
        occupation: str | None = None,
        user_role: str | None = "front-desk",
        user_office_id: int | None = None,
    ) -> TenantData:
        existing = self.get_tenant(
            tenant_id,
            user_role=user_role,
            user_office_id=user_office_id,
        )
        payload = TenantData(
            first_name=existing.first_name,
            last_name=existing.last_name,
            email=email or existing.email,
            phone=phone or existing.phone or "",
            dob=existing.dob,
            occupation=occupation if occupation is not None else existing.occupation,
            status=existing.status,
        )
        self.update_tenant(
            tenant_id=tenant_id,
            data=payload,
            user_role=user_role,
            user_office_id=user_office_id,
        )
        return self.get_tenant(
            tenant_id,
            user_role=user_role,
            user_office_id=user_office_id,
        )

    def deactivate_tenant(
        self,
        tenant_id: int,
        user_role: str | None = "front-desk",
        user_office_id: int | None = None,
    ) -> TenantData:
        return self._set_status(
            tenant_id=tenant_id,
            status="INACTIVE",
            user_role=user_role,
            user_office_id=user_office_id,
        )

    def blacklist_tenant(
        self,
        tenant_id: int,
        user_role: str | None = "admin",
        user_office_id: int | None = None,
    ) -> TenantData:
        if not self.can_blacklist_tenants(user_role):
            raise OperationNotAllowedError("Only Admin or Manager can blacklist tenants.")
        return self._set_status(
            tenant_id=tenant_id,
            status="BLACKLISTED",
            user_role=user_role,
            user_office_id=user_office_id,
        )

    def reactivate_tenant(
        self,
        tenant_id: int,
        user_role: str | None = "front-desk",
        user_office_id: int | None = None,
    ) -> TenantData:
        existing = self.get_tenant(
            tenant_id,
            user_role=user_role,
            user_office_id=user_office_id,
        )
        if existing.status == "BLACKLISTED" and not self.can_blacklist_tenants(user_role):
            raise ValidationError("Cannot reactivate a blacklisted tenant")
        return self._set_status(
            tenant_id=tenant_id,
            status="ACTIVE",
            user_role=user_role,
            user_office_id=user_office_id,
        )

    def _set_status(
        self,
        tenant_id: int,
        status: str,
        user_role: str | None,
        user_office_id: int | None,
    ) -> TenantData:
        if not self.can_manage_tenants(user_role):
            raise OperationNotAllowedError("You are not allowed to change tenant status.")

        normalized_status = self._normalize_status(status)
        scope_office_id = self._resolve_scope_office_id(user_role, user_office_id)
        with get_session() as session:
            repo = TenantRepository(session)
            record = repo.get_by_id(tenant_id, office_id=scope_office_id)
            if record is None:
                raise NotFoundError(f"Tenant with ID {tenant_id} not found")
            repo.update_status(tenant_id, normalized_status)

        return self.get_tenant(
            tenant_id,
            user_role=user_role,
            user_office_id=user_office_id,
        )

    def _validate_data(
        self,
        data: TenantData,
        require_ni: bool,
    ) -> TenantData:
        first_name = data.first_name.strip()
        last_name = data.last_name.strip()
        email = data.email.strip().lower()
        phone = data.phone.strip()
        occupation = data.occupation.strip() if data.occupation else None

        validate_required(first_name, "First name")
        validate_required(last_name, "Last name")
        validate_email(email)
        validate_phone(phone)

        ni_number = (data.ni_number or "").strip().upper().replace(" ", "")
        if require_ni:
            validate_ni_number(ni_number)
        elif ni_number:
            validate_ni_number(ni_number)
        else:
            ni_number = None

        dob = self._normalize_dob(data.dob)
        status = self._normalize_status(data.status)

        return TenantData(
            first_name=first_name,
            last_name=last_name,
            email=email,
            phone=phone,
            ni_number=ni_number,
            dob=dob,
            occupation=occupation,
            status=status,
            tenant_id=data.tenant_id,
            created_by_employee_id=data.created_by_employee_id,
            created_at=data.created_at,
            created_by_label=data.created_by_label,
            lease_count=data.lease_count,
            active_lease_count=data.active_lease_count,
            complaint_count=data.complaint_count,
            payment_count=data.payment_count,
        )

    def _normalize_dob(self, dob: str | date | None) -> date | None:
        if dob in {None, ""}:
            return None
        return validate_date_of_birth(dob)

    def _normalize_status(self, value: str | None) -> str:
        normalized = (value or "ACTIVE").strip().upper()
        if normalized not in self.ALLOWED_STATUSES:
            allowed = ", ".join(sorted(self.ALLOWED_STATUSES))
            raise ValidationError(f"Tenant status must be one of: {allowed}")
        return normalized

    @staticmethod
    def _to_row(record: TenantRecord) -> TenantRow:
        return TenantRow(
            id=record.id,
            full_name=f"{record.first_name} {record.last_name}".strip(),
            email=record.email,
            phone=record.phone,
            occupation=record.occupation,
            status=record.status,
            active_lease_count=record.active_lease_count,
            complaint_count=record.complaint_count,
        )

    @staticmethod
    def _to_detail(record: TenantRecord) -> TenantData:
        return TenantData(
            tenant_id=record.id,
            first_name=record.first_name,
            last_name=record.last_name,
            email=record.email,
            phone=record.phone or "",
            dob=record.dob,
            occupation=record.occupation,
            status=record.status,
            created_by_employee_id=record.created_by_employee_id,
            created_at=record.created_at,
            created_by_label=record.created_by_label,
            lease_count=record.lease_count,
            active_lease_count=record.active_lease_count,
            complaint_count=record.complaint_count,
            payment_count=record.payment_count,
        )
