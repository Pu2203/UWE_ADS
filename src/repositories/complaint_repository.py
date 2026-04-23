"""Repository for Complaint operations.
Author: Aceline - 24019399
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime

from sqlalchemy import text
from sqlalchemy.orm import Session


@dataclass
class ComplaintRecord:
    id: int
    tenant_id: int
    apartment_id: int | None
    handled_by_employee_id: int | None
    description: str
    date_submitted: date
    complaint_status: str
    closed_at: datetime | None


class ComplaintRepository:
    """Handles complaint persistence using SQL queries."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def tenant_exists(self, tenant_id: int) -> bool:
        row = self._session.execute(
            text("SELECT 1 FROM tenant WHERE id = :tenant_id LIMIT 1"),
            {"tenant_id": tenant_id},
        ).first()
        return row is not None

    def apartment_exists(self, apartment_id: int) -> bool:
        row = self._session.execute(
            text("SELECT 1 FROM apartment WHERE id = :apartment_id LIMIT 1"),
            {"apartment_id": apartment_id},
        ).first()
        return row is not None

    def get_employee_id_by_account(self, account_id: int) -> int | None:
        row = self._session.execute(
            text(
                "SELECT employee_id "
                "FROM employee_account "
                "WHERE account_id = :account_id "
                "LIMIT 1"
            ),
            {"account_id": account_id},
        ).first()
        if row is None:
            return None
        return int(row.employee_id)

    def create(
        self,
        tenant_id: int,
        description: str,
        date_submitted: date,
        apartment_id: int | None = None,
        complaint_status: str = "OPEN",
    ) -> int:
        self._session.execute(
            text(
                "INSERT INTO complaint ("
                "tenant_id, apartment_id, description, date_submitted, complaint_status"
                ") VALUES ("
                ":tenant_id, :apartment_id, :description, :date_submitted, :complaint_status"
                ")"
            ),
            {
                "tenant_id": tenant_id,
                "apartment_id": apartment_id,
                "description": description,
                "date_submitted": date_submitted,
                "complaint_status": complaint_status,
            },
        )
        complaint_id = self._session.execute(text("SELECT LAST_INSERT_ID() AS id")).scalar_one()
        return int(complaint_id)

    def get_by_id(self, complaint_id: int) -> ComplaintRecord | None:
        row = self._session.execute(
            text(
                "SELECT id, tenant_id, apartment_id, handled_by_employee_id, "
                "description, date_submitted, complaint_status, closed_at "
                "FROM complaint "
                "WHERE id = :complaint_id "
                "LIMIT 1"
            ),
            {"complaint_id": complaint_id},
        ).first()
        if row is None:
            return None
        return self._to_record(row)

    def get_all(self) -> list[ComplaintRecord]:
        rows = self._session.execute(
            text(
                "SELECT id, tenant_id, apartment_id, handled_by_employee_id, "
                "description, date_submitted, complaint_status, closed_at "
                "FROM complaint "
                "ORDER BY id DESC"
            )
        ).all()
        return [self._to_record(row) for row in rows]

    def find_by_tenant(self, tenant_id: int) -> list[ComplaintRecord]:
        """Get all complaints for a specific tenant."""
        rows = self._session.execute(
            text(
                "SELECT id, tenant_id, apartment_id, handled_by_employee_id, "
                "description, date_submitted, complaint_status, closed_at "
                "FROM complaint "
                "WHERE tenant_id = :tenant_id "
                "ORDER BY id DESC"
            ),
            {"tenant_id": tenant_id},
        ).all()
        return [self._to_record(row) for row in rows]

    def find_by_status(self, status: str) -> list[ComplaintRecord]:
        """Get all complaints with a given status."""
        rows = self._session.execute(
            text(
                "SELECT id, tenant_id, apartment_id, handled_by_employee_id, "
                "description, date_submitted, complaint_status, closed_at "
                "FROM complaint "
                "WHERE complaint_status = :status "
                "ORDER BY id DESC"
            ),
            {"status": status},
        ).all()
        return [self._to_record(row) for row in rows]

    def find_by_apartment(self, apartment_id: int) -> list[ComplaintRecord]:
        """Get all complaints for a specific apartment."""
        rows = self._session.execute(
            text(
                "SELECT id, tenant_id, apartment_id, handled_by_employee_id, "
                "description, date_submitted, complaint_status, closed_at "
                "FROM complaint "
                "WHERE apartment_id = :apartment_id "
                "ORDER BY id DESC"
            ),
            {"apartment_id": apartment_id},
        ).all()
        return [self._to_record(row) for row in rows]

    def update_status(
        self,
        complaint_id: int,
        complaint_status: str,
        handled_by_employee_id: int | None,
        closed_at: datetime | None,
    ) -> None:
        self._session.execute(
            text(
                "UPDATE complaint "
                "SET complaint_status = :complaint_status, "
                "handled_by_employee_id = :handled_by_employee_id, "
                "closed_at = :closed_at "
                "WHERE id = :complaint_id"
            ),
            {
                "complaint_status": complaint_status,
                "handled_by_employee_id": handled_by_employee_id,
                "closed_at": closed_at,
                "complaint_id": complaint_id,
            },
        )

    @staticmethod
    def _to_record(row: object) -> ComplaintRecord:
        return ComplaintRecord(
            id=int(row.id),
            tenant_id=int(row.tenant_id),
            apartment_id=int(row.apartment_id) if row.apartment_id is not None else None,
            handled_by_employee_id=(
                int(row.handled_by_employee_id)
                if row.handled_by_employee_id is not None
                else None
            ),
            description=str(row.description),
            date_submitted=row.date_submitted,
            complaint_status=str(row.complaint_status),
            closed_at=row.closed_at,
        )
