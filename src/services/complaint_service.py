"""Complaint management service.
Author: Aceline - 24019399
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime

from src.core.exceptions import NotFoundError, ValidationError
from src.core.validators import validate_required
from src.database.session_manager import get_session
from src.repositories.complaint_repository import ComplaintRecord
from src.repositories.complaint_repository import ComplaintRepository


@dataclass
class ComplaintRow:
    """Flat representation of a complaint for the view layer."""
    id: int
    tenant_id: int
    apartment_id: int | None
    description: str
    date_submitted: date
    status: str
    handled_by_employee_id: int | None
    closed_at: datetime | None


class ComplaintService:
    """Business logic for complaint lifecycle."""

    VALID_STATUSES = ("OPEN", "IN_PROGRESS", "RESOLVED", "CLOSED")

    # ── Create ──────────────────────────────────────────

    def submit_complaint(
        self,
        tenant_id: int,
        description: str,
        apartment_id: int | None = None,
    ) -> int:
        """Submit a new complaint. Returns the new complaint ID."""
        validate_required(description, "Description")

        with get_session() as session:
            repo = ComplaintRepository(session)
            if not repo.tenant_exists(tenant_id):
                raise NotFoundError(f"Tenant with ID {tenant_id} does not exist")
            if apartment_id is not None and not repo.apartment_exists(apartment_id):
                raise NotFoundError(f"Apartment with ID {apartment_id} does not exist")
            complaint_id = repo.create(
                tenant_id=tenant_id,
                apartment_id=apartment_id,
                description=description.strip(),
                date_submitted=date.today(),
                complaint_status="OPEN",
            )

        return complaint_id

    # ── Retrieval ───────────────────────────────────────

    def get_complaint(self, complaint_id: int) -> ComplaintRow:
        """Get a single complaint by ID."""
        with get_session() as session:
            repo = ComplaintRepository(session)
            complaint = repo.get_by_id(complaint_id)
            if complaint is None:
                raise NotFoundError(f"Complaint with ID {complaint_id} not found")
            return self._to_row(complaint)

    def list_complaints(self) -> list[ComplaintRow]:
        """Get all complaints."""
        with get_session() as session:
            repo = ComplaintRepository(session)
            return [self._to_row(c) for c in repo.get_all()]

    def list_by_tenant(self, tenant_id: int) -> list[ComplaintRow]:
        """Get all complaints for a specific tenant."""
        with get_session() as session:
            repo = ComplaintRepository(session)
            return [self._to_row(c) for c in repo.find_by_tenant(tenant_id)]

    def list_by_status(self, status: str) -> list[ComplaintRow]:
        """Get all complaints filtered by status."""
        if status not in self.VALID_STATUSES:
            raise ValidationError(
                f"Invalid status '{status}'. Must be one of: {', '.join(self.VALID_STATUSES)}"
            )
        with get_session() as session:
            repo = ComplaintRepository(session)
            return [self._to_row(c) for c in repo.find_by_status(status)]

    # ── Status updates ──────────────────────────────────

    def update_status(
        self,
        complaint_id: int,
        new_status: str,
        handled_by_employee_id: int | None = None,
    ) -> None:
        """Update the status of a complaint."""
        if new_status not in self.VALID_STATUSES:
            raise ValidationError(
                f"Invalid status '{new_status}'. Must be one of: {', '.join(self.VALID_STATUSES)}"
            )

        with get_session() as session:
            repo = ComplaintRepository(session)
            complaint = repo.get_by_id(complaint_id)
            if complaint is None:
                raise NotFoundError(f"Complaint with ID {complaint_id} not found")

            if complaint.complaint_status == "CLOSED":
                raise ValidationError("Cannot update a closed complaint")

            employee_id = complaint.handled_by_employee_id
            if handled_by_employee_id is not None:
                mapped_employee_id = repo.get_employee_id_by_account(handled_by_employee_id)
                if mapped_employee_id is not None:
                    employee_id = mapped_employee_id

            closed_at = complaint.closed_at
            if new_status == "CLOSED":
                closed_at = datetime.now()

            repo.update_status(
                complaint_id=complaint_id,
                complaint_status=new_status,
                handled_by_employee_id=employee_id,
                closed_at=closed_at,
            )

    def close_complaint(
        self,
        complaint_id: int,
        handled_by_employee_id: int | None = None,
    ) -> None:
        """Close a complaint."""
        self.update_status(complaint_id, "CLOSED", handled_by_employee_id)

    # ── Private helpers ─────────────────────────────────

    @staticmethod
    def _to_row(complaint: ComplaintRecord) -> ComplaintRow:
        return ComplaintRow(
            id=complaint.id,
            tenant_id=complaint.tenant_id,
            apartment_id=complaint.apartment_id,
            description=complaint.description,
            date_submitted=complaint.date_submitted,
            status=complaint.complaint_status,
            handled_by_employee_id=complaint.handled_by_employee_id,
            closed_at=complaint.closed_at,
        )
