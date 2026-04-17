"""Tenant management service — registration, lookup, update, deactivation.
Author: Aceline - 24019399
"""
from __future__ import annotations

from datetime import date
from typing import Any

from sqlalchemy.orm import Session

from src.core.exceptions import DuplicateError, NotFoundError, ValidationError
from src.core.security import encode_ni_number, hash_ni_number
from src.core.validators import (
    validate_date_of_birth,
    validate_email,
    validate_ni_number,
    validate_phone,
    validate_required,
)
from src.models.tenant import Tenant
from src.models.tenant_info import TenantInfo
from src.repositories.tenant_repository import TenantRepository


class TenantService:
    """Business logic for tenant lifecycle."""

    def __init__(self, session: Session) -> None:
        self._session = session
        self._repo = TenantRepository(session)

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
    ) -> dict:
        """Register a new tenant with profile.

        Validates all fields, checks for duplicate NI and email,
        creates both Tenant and TenantInfo records.

        Returns dict with 'tenant' and 'profile' keys.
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

        # ── Check for duplicates ──
        ni_hash = hash_ni_number(ni_number)
        existing_ni = self._repo.find_by_ni_hash(ni_hash)
        if existing_ni is not None:
            raise DuplicateError(
                f"A tenant with this NI number already exists (ID: {existing_ni.tenant_id})"
            )

        existing_email = self._repo.find_by_email(email)
        if existing_email is not None:
            raise DuplicateError(
                f"A tenant with email '{email}' already exists"
            )

        # ── Create tenant record (status defaults to ACTIVE) ──
        tenant = Tenant(created_by_employee_id=created_by_employee_id)
        self._repo.add(tenant)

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
        self._repo.add_profile(profile)

        self._session.commit()
        return {"tenant": tenant, "profile": profile}

    # ── Retrieval ───────────────────────────────────────

    def get_tenant(self, tenant_id: int) -> dict:
        """Get a tenant with their profile. Raises NotFoundError if missing."""
        result = self._repo.get_tenant_with_profile(tenant_id)
        if result is None:
            raise NotFoundError(f"Tenant with ID {tenant_id} not found")
        return result

    def list_tenants(self) -> list[dict]:
        """Get all tenants with their profiles."""
        return self._repo.get_all_with_profiles()

    def search_tenants(self, name: str) -> list[TenantInfo]:
        """Search tenants by first or last name (partial match)."""
        validate_required(name, "Search term")
        return self._repo.search_by_name(name)

    # ── Update ──────────────────────────────────────────

    def update_contact_details(
        self,
        tenant_id: int,
        email: str | None = None,
        phone: str | None = None,
        occupation: str | None = None,
    ) -> TenantInfo:
        """Update a tenant's contact information."""
        profile = self._repo.get_profile(tenant_id)
        if profile is None:
            raise NotFoundError(f"Profile for tenant {tenant_id} not found")

        if email is not None:
            validate_email(email)
            # Check email isn't taken by another tenant
            existing = self._repo.find_by_email(email)
            if existing is not None and existing.tenant_id != tenant_id:
                raise DuplicateError(f"Email '{email}' is already in use")
            profile.email = email.strip().lower()

        if phone is not None:
            validate_phone(phone)
            profile.phone = phone.strip()

        if occupation is not None:
            profile.occupation = occupation.strip()

        self._repo.update_profile(profile)
        self._session.commit()
        return profile

    # ── Status management ───────────────────────────────

    def deactivate_tenant(self, tenant_id: int) -> Tenant:
        """Set tenant status to INACTIVE."""
        tenant = self._repo.get_by_id(tenant_id)
        if tenant is None:
            raise NotFoundError(f"Tenant with ID {tenant_id} not found")
        tenant.status = "INACTIVE"
        self._session.commit()
        return tenant

    def blacklist_tenant(self, tenant_id: int) -> Tenant:
        """Set tenant status to BLACKLISTED."""
        tenant = self._repo.get_by_id(tenant_id)
        if tenant is None:
            raise NotFoundError(f"Tenant with ID {tenant_id} not found")
        tenant.status = "BLACKLISTED"
        self._session.commit()
        return tenant

    def reactivate_tenant(self, tenant_id: int) -> Tenant:
        """Set tenant status back to ACTIVE."""
        tenant = self._repo.get_by_id(tenant_id)
        if tenant is None:
            raise NotFoundError(f"Tenant with ID {tenant_id} not found")
        if tenant.status == "BLACKLISTED":
            raise ValidationError("Cannot reactivate a blacklisted tenant")
        tenant.status = "ACTIVE"
        self._session.commit()
        return tenant