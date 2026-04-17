"""Complaint management service.
Author: Aceline - 24019399
"""
from __future__ import annotations

from datetime import date, datetime

from sqlalchemy.orm import Session

from src.core.exceptions import NotFoundError, ValidationError
from src.core.validators import validate_required
from src.models.complaint import Complaint
from src.repositories.complaint_repository import ComplaintRepository


class ComplaintService:
    """Business logic for complaint lifecycle."""

    VALID_STATUSES = ("OPEN", "IN_PROGRESS", "RESOLVED", "CLOSED")

    def __init__(self, session: Session) -> None:
        self._session = session
        self._repo = ComplaintRepository(session)

    # ── Create ──────────────────────────────────────────

    def submit_complaint(
        self,
        tenant_id: int,
        description: str,
        apartment_id: int | None = None,
    ) -> Complaint:
        """Submit a new complaint from a tenant."""
        validate_required(description, "Description")

        complaint = Complaint(
            tenant_id=tenant_id,
            apartment_id=apartment_id,
            description=description.strip(),
            date_submitted=date.today(),
            complaint_status="OPEN",
        )
        self._repo.add(complaint)
        self._session.commit()
        return complaint

    # ── Retrieval ───────────────────────────────────────

    def get_complaint(self, complaint_id: int) -> Complaint:
        """Get a single complaint by ID."""
        complaint = self._repo.get_by_id(complaint_id)
        if complaint is None:
            raise NotFoundError(f"Complaint with ID {complaint_id} not found")
        return complaint

    def list_complaints(self) -> list[Complaint]:
        """Get all complaints."""
        return self._repo.get_all()

    def list_by_tenant(self, tenant_id: int) -> list[Complaint]:
        """Get all complaints for a specific tenant."""
        return self._repo.find_by_tenant(tenant_id)

    def list_by_status(self, status: str) -> list[Complaint]:
        """Get all complaints filtered by status."""
        if status not in self.VALID_STATUSES:
            raise ValidationError(
                f"Invalid status '{status}'. Must be one of: {', '.join(self.VALID_STATUSES)}"
            )
        return self._repo.find_by_status(status)

    # ── Status updates ──────────────────────────────────

    def update_status(
        self,
        complaint_id: int,
        new_status: str,
        handled_by_employee_id: int | None = None,
    ) -> Complaint:
        """Update the status of a complaint."""
        if new_status not in self.VALID_STATUSES:
            raise ValidationError(
                f"Invalid status '{new_status}'. Must be one of: {', '.join(self.VALID_STATUSES)}"
            )

        complaint = self.get_complaint(complaint_id)

        if complaint.complaint_status == "CLOSED":
            raise ValidationError("Cannot update a closed complaint")

        complaint.complaint_status = new_status

        if handled_by_employee_id is not None:
            complaint.handled_by_employee_id = handled_by_employee_id

        if new_status == "CLOSED":
            complaint.closed_at = datetime.now()

        self._session.commit()
        return complaint

    def close_complaint(
        self,
        complaint_id: int,
        handled_by_employee_id: int | None = None,
    ) -> Complaint:
        """Close a complaint (shorthand for update_status to CLOSED)."""
        return self.update_status(complaint_id, "CLOSED", handled_by_employee_id)