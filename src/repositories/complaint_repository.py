"""Repository for Complaint operations.
Author: Aceline - 24019399
"""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.models.complaint import Complaint
from src.repositories.base_repository import BaseRepository


class ComplaintRepository(BaseRepository[Complaint]):
    """Handles Complaint persistence."""

    def __init__(self, session: Session) -> None:
        super().__init__(session, Complaint)

    def find_by_tenant(self, tenant_id: int) -> list[Complaint]:
        """Get all complaints for a specific tenant."""
        stmt = select(Complaint).where(Complaint.tenant_id == tenant_id)
        return list(self._session.scalars(stmt))

    def find_by_status(self, status: str) -> list[Complaint]:
        """Get all complaints with a given status."""
        stmt = select(Complaint).where(Complaint.complaint_status == status)
        return list(self._session.scalars(stmt))

    def find_by_apartment(self, apartment_id: int) -> list[Complaint]:
        """Get all complaints for a specific apartment."""
        stmt = select(Complaint).where(Complaint.apartment_id == apartment_id)
        return list(self._session.scalars(stmt))