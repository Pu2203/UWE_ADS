"""Tenant management service — registration, lookup, update, deactivation.
Author: Aceline - 24019399
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from sqlalchemy import text

from src.core.exceptions import DuplicateError, NotFoundError, ValidationError
from src.core.security import encode_ni_number, hash_ni_number
from src.core.validators import (
    validate_date_of_birth,
    validate_email,
    validate_ni_number,
    validate_phone,
    validate_required,
)
from src.database.session_manager import get_session
from src.models.tenant import Tenant
from src.models.tenant_info import TenantInfo
from src.repositories.tenant_repository import TenantRepository


@dataclass
class TenantRow:
    """Flat representation of a tenant for the view layer."""
    id: int
    first_name: str
    last_name: str
    email: str
    phone: str | None
    occupation: str | None
    dob: date | None
    status: str


class TenantService:
    """Business logic for tenant lifecycle."""

    # ── Registration ────────────────────────────────────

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
    ) -> int:
        """Register a new tenant with profile.

        Validates all fields, checks for duplicate NI and email,
        creates both Tenant and TenantInfo records.

        Returns the new tenant ID.
        """
        # ── Validate inputs ──
        validate_required(first_name, "First name")
        validate_required(last_name, "Last name")
        validate_email(email)
        validate_phone(phone)
        validate_ni_number(ni_number)

        dob_date = None
        if dob is not None:
            dob_date = validate_date_of_birth(dob)

        ni_hash = hash_ni_number(ni_number)

        with get_session() as session:
            repo = TenantRepository(session)

            # ── Check for duplicates ──
            existing_ni = repo.find_by_ni_hash(ni_hash)
            if existing_ni is not None:
                raise DuplicateError(
                    f"A tenant with this NI number already exists (ID: {existing_ni.tenant_id})"
                )

            existing_email = repo.find_by_email(email)
            if existing_email is not None:
                raise DuplicateError(
                    f"A tenant with email '{email}' already exists"
                )

            # ── Resolve account_id → employee_id ──
            emp_row = session.execute(
                text("SELECT employee_id FROM employee_account WHERE account_id = :aid"),
                {"aid": created_by_employee_id},
            ).first()
            if emp_row is None:
                raise ValidationError("No employee linked to this account")
            employee_id = emp_row[0]

            # ── Create tenant record ──
            tenant = Tenant(created_by_employee_id=employee_id)
            repo.add(tenant)

            # ── Create profile record ──
            profile = TenantInfo(
                tenant_id=tenant.id,
                first_name=first_name.strip(),
                last_name=last_name.strip(),
                email=email.strip().lower(),
                phone=phone.strip(),
                ni_cipher=encode_ni_number(ni_number),
                ni_hash=ni_hash,
                dob=dob_date,
                occupation=occupation.strip() if occupation else None,
            )
            repo.add_profile(profile)

            tenant_id = tenant.id

        return tenant_id

    # ── Retrieval ───────────────────────────────────────

    def get_tenant(self, tenant_id: int) -> TenantRow:
        """Get a tenant with their profile as a flat row."""
        with get_session() as session:
            repo = TenantRepository(session)
            result = repo.get_tenant_with_profile(tenant_id)
            if result is None:
                raise NotFoundError(f"Tenant with ID {tenant_id} not found")
            return self._to_row(result["tenant"], result["profile"])

    def list_tenants(self) -> list[TenantRow]:
        """Get all tenants with their profiles."""
        with get_session() as session:
            repo = TenantRepository(session)
            results = repo.get_all_with_profiles()
            return [self._to_row(r["tenant"], r["profile"]) for r in results]

    def search_tenants(self, name: str) -> list[TenantRow]:
        """Search tenants by first or last name (partial match)."""
        validate_required(name, "Search term")
        with get_session() as session:
            repo = TenantRepository(session)
            profiles = repo.search_by_name(name)
            rows = []
            for p in profiles:
                tenant = repo.get_by_id(p.tenant_id)
                if tenant is not None:
                    rows.append(self._to_row(tenant, p))
            return rows

    # ── Update ──────────────────────────────────────────

    def update_contact_details(
        self,
        tenant_id: int,
        email: str | None = None,
        phone: str | None = None,
        occupation: str | None = None,
    ) -> None:
        """Update a tenant's contact information."""
        if email is not None:
            validate_email(email)
        if phone is not None:
            validate_phone(phone)

        with get_session() as session:
            repo = TenantRepository(session)
            profile = repo.get_profile(tenant_id)
            if profile is None:
                raise NotFoundError(f"Profile for tenant {tenant_id} not found")

            if email is not None:
                existing = repo.find_by_email(email)
                if existing is not None and existing.tenant_id != tenant_id:
                    raise DuplicateError(f"Email '{email}' is already in use")
                profile.email = email.strip().lower()

            if phone is not None:
                profile.phone = phone.strip()

            if occupation is not None:
                profile.occupation = occupation.strip()

            repo.update_profile(profile)

    # ── Status management ───────────────────────────────

    def deactivate_tenant(self, tenant_id: int) -> None:
        """Set tenant status to INACTIVE."""
        with get_session() as session:
            repo = TenantRepository(session)
            tenant = repo.get_by_id(tenant_id)
            if tenant is None:
                raise NotFoundError(f"Tenant with ID {tenant_id} not found")
            tenant.status = "INACTIVE"

    def blacklist_tenant(self, tenant_id: int) -> None:
        """Set tenant status to BLACKLISTED."""
        with get_session() as session:
            repo = TenantRepository(session)
            tenant = repo.get_by_id(tenant_id)
            if tenant is None:
                raise NotFoundError(f"Tenant with ID {tenant_id} not found")
            tenant.status = "BLACKLISTED"

    def reactivate_tenant(self, tenant_id: int) -> None:
        """Set tenant status back to ACTIVE."""
        with get_session() as session:
            repo = TenantRepository(session)
            tenant = repo.get_by_id(tenant_id)
            if tenant is None:
                raise NotFoundError(f"Tenant with ID {tenant_id} not found")
            if tenant.status == "BLACKLISTED":
                raise ValidationError("Cannot reactivate a blacklisted tenant")
            tenant.status = "ACTIVE"

    # ── Private helpers ─────────────────────────────────

    @staticmethod
    def _to_row(tenant: Tenant, profile: TenantInfo) -> TenantRow:
        return TenantRow(
            id=tenant.id,
            first_name=profile.first_name,
            last_name=profile.last_name,
            email=profile.email,
            phone=profile.phone,
            occupation=profile.occupation,
            dob=profile.dob,
            status=tenant.status,
        )