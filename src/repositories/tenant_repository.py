"""Repository for Tenant and TenantInfo (tenant_profile) operations.
Author: <YOUR NAME> - <YOUR STUDENT ID>
"""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.models.tenant import Tenant
from src.models.tenant_info import TenantInfo
from src.repositories.base_repository import BaseRepository


class TenantRepository(BaseRepository[Tenant]):
    """Handles Tenant + TenantInfo persistence."""

    def __init__(self, session: Session) -> None:
        super().__init__(session, Tenant)

    # ── TenantInfo helpers ──────────────────────────────

    def get_profile(self, tenant_id: int) -> TenantInfo | None:
        """Get the profile (tenant_profile) for a given tenant."""
        stmt = select(TenantInfo).where(TenantInfo.tenant_id == tenant_id)
        return self._session.scalars(stmt).first()

    def add_profile(self, profile: TenantInfo) -> TenantInfo:
        """Insert a new tenant profile record."""
        self._session.add(profile)
        self._session.flush()
        return profile

    def update_profile(self, profile: TenantInfo) -> TenantInfo:
        """Update an existing tenant profile (session tracks changes)."""
        self._session.flush()
        return profile

    # ── Lookup methods ──────────────────────────────────

    def find_by_ni_hash(self, ni_hash: bytes) -> TenantInfo | None:
        """Find a tenant profile by NI hash (for duplicate detection)."""
        stmt = select(TenantInfo).where(TenantInfo.ni_hash == ni_hash)
        return self._session.scalars(stmt).first()

    def find_by_email(self, email: str) -> TenantInfo | None:
        """Find a tenant profile by email address."""
        stmt = select(TenantInfo).where(TenantInfo.email == email)
        return self._session.scalars(stmt).first()

    def get_tenant_with_profile(self, tenant_id: int) -> dict | None:
        """Get tenant + profile joined together."""
        stmt = (
            select(Tenant, TenantInfo)
            .join(TenantInfo, TenantInfo.tenant_id == Tenant.id)
            .where(Tenant.id == tenant_id)
        )
        row = self._session.execute(stmt).first()
        if row is None:
            return None
        return {"tenant": row[0], "profile": row[1]}

    def get_all_with_profiles(self) -> list[dict]:
        """Get all tenants joined with their profiles."""
        stmt = (
            select(Tenant, TenantInfo)
            .join(TenantInfo, TenantInfo.tenant_id == Tenant.id)
        )
        rows = self._session.execute(stmt).all()
        return [{"tenant": row[0], "profile": row[1]} for row in rows]

    def search_by_name(self, name: str) -> list[TenantInfo]:
        """Search tenant profiles by first or last name (partial match)."""
        pattern = f"%{name}%"
        stmt = select(TenantInfo).where(
            (TenantInfo.first_name.ilike(pattern))
            | (TenantInfo.last_name.ilike(pattern))
        )
        return list(self._session.scalars(stmt))