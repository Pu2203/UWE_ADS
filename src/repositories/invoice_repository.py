"""Repository for Invoice persistence operations.
Author: Onel - 23036364
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from sqlalchemy import text
from sqlalchemy.orm import Session


@dataclass
class InvoiceRecord:
    id: int
    lease_id: int
    invoice_number: str
    issue_date: date
    due_date: date
    amount: Decimal
    invoice_status: str
    tenant_first_name: str | None = None
    tenant_last_name: str | None = None
    apartment_number: str | None = None


class InvoiceRepository:
    """Handles invoice table persistence using raw SQL."""

    def __init__(self, session: Session) -> None:
        self._session = session

    # ── Queries ─────────────────────────────────────────

    def list_all(
        self,
        status: str | None = None,
        lease_id: int | None = None,
        search: str | None = None,
    ) -> list[InvoiceRecord]:
        query = (
            "SELECT i.id, i.lease_id, i.invoice_number, i.issue_date, i.due_date, "
            "i.amount, i.invoice_status, "
            "tp.first_name AS tenant_first_name, tp.last_name AS tenant_last_name, "
            "ap.apartment_number "
            "FROM invoice i "
            "JOIN lease_agreement la ON la.id = i.lease_id "
            "JOIN tenant_profile tp ON tp.tenant_id = la.tenant_id "
            "JOIN apartment ap ON ap.id = la.apartment_id "
            "WHERE 1=1 "
        )
        params: dict[str, object] = {}

        if status:
            query += "AND i.invoice_status = :status "
            params["status"] = status
        if lease_id is not None:
            query += "AND i.lease_id = :lease_id "
            params["lease_id"] = lease_id
        if search and search.strip():
            query += (
                "AND (i.invoice_number LIKE :search "
                "OR tp.first_name LIKE :search "
                "OR tp.last_name LIKE :search "
                "OR ap.apartment_number LIKE :search) "
            )
            params["search"] = f"%{search.strip()}%"

        query += "ORDER BY i.due_date DESC"

        rows = self._session.execute(text(query), params).all()
        return [self._map_row(r) for r in rows]

    def get_by_id(self, invoice_id: int) -> InvoiceRecord | None:
        row = self._session.execute(
            text(
                "SELECT i.id, i.lease_id, i.invoice_number, i.issue_date, i.due_date, "
                "i.amount, i.invoice_status, "
                "tp.first_name AS tenant_first_name, tp.last_name AS tenant_last_name, "
                "ap.apartment_number "
                "FROM invoice i "
                "JOIN lease_agreement la ON la.id = i.lease_id "
                "JOIN tenant_profile tp ON tp.tenant_id = la.tenant_id "
                "JOIN apartment ap ON ap.id = la.apartment_id "
                "WHERE i.id = :id"
            ),
            {"id": invoice_id},
        ).first()
        if row is None:
            return None
        return self._map_row(row)

    def get_by_invoice_number(self, invoice_number: str) -> InvoiceRecord | None:
        row = self._session.execute(
            text(
                "SELECT i.id, i.lease_id, i.invoice_number, i.issue_date, i.due_date, "
                "i.amount, i.invoice_status, "
                "tp.first_name AS tenant_first_name, tp.last_name AS tenant_last_name, "
                "ap.apartment_number "
                "FROM invoice i "
                "JOIN lease_agreement la ON la.id = i.lease_id "
                "JOIN tenant_profile tp ON tp.tenant_id = la.tenant_id "
                "JOIN apartment ap ON ap.id = la.apartment_id "
                "WHERE i.invoice_number = :inv_no"
            ),
            {"inv_no": invoice_number},
        ).first()
        if row is None:
            return None
        return self._map_row(row)

    def get_overdue_invoices(self, as_of: date) -> list[InvoiceRecord]:
        """Return invoices past due_date that are not PAID or CANCELLED."""
        rows = self._session.execute(
            text(
                "SELECT i.id, i.lease_id, i.invoice_number, i.issue_date, i.due_date, "
                "i.amount, i.invoice_status, "
                "tp.first_name AS tenant_first_name, tp.last_name AS tenant_last_name, "
                "ap.apartment_number "
                "FROM invoice i "
                "JOIN lease_agreement la ON la.id = i.lease_id "
                "JOIN tenant_profile tp ON tp.tenant_id = la.tenant_id "
                "JOIN apartment ap ON ap.id = la.apartment_id "
                "WHERE i.due_date < :as_of "
                "AND i.invoice_status NOT IN ('PAID', 'CANCELLED') "
                "ORDER BY i.due_date"
            ),
            {"as_of": as_of},
        ).all()
        return [self._map_row(r) for r in rows]

    # ── Mutations ───────────────────────────────────────

    def create(
        self,
        lease_id: int,
        invoice_number: str,
        issue_date: date,
        due_date: date,
        amount: Decimal,
        invoice_status: str = "DRAFT",
    ) -> int:
        self._session.execute(
            text(
                "INSERT INTO invoice (lease_id, invoice_number, issue_date, due_date, amount, invoice_status) "
                "VALUES (:lease_id, :invoice_number, :issue_date, :due_date, :amount, :invoice_status)"
            ),
            {
                "lease_id": lease_id,
                "invoice_number": invoice_number,
                "issue_date": issue_date,
                "due_date": due_date,
                "amount": float(amount),
                "invoice_status": invoice_status,
            },
        )
        return int(
            self._session.execute(text("SELECT LAST_INSERT_ID() AS id")).scalar_one()
        )

    def update_status(self, invoice_id: int, new_status: str) -> None:
        self._session.execute(
            text("UPDATE invoice SET invoice_status = :status WHERE id = :id"),
            {"status": new_status, "id": invoice_id},
        )

    def get_total_paid(self, invoice_id: int) -> Decimal:
        """Sum of successful payments against an invoice."""
        result = self._session.execute(
            text(
                "SELECT COALESCE(SUM(p.amount), 0) AS total "
                "FROM payment p "
                "WHERE p.invoice_id = :id AND p.payment_status = 'SUCCESS'"
            ),
            {"id": invoice_id},
        ).scalar_one()
        return Decimal(str(result))

    def next_invoice_number(self) -> str:
        """Generate the next sequential invoice number (INV-NNNNNN)."""
        last = self._session.execute(
            text(
                "SELECT invoice_number FROM invoice "
                "ORDER BY id DESC LIMIT 1"
            )
        ).scalar()
        if last is None:
            return "INV-000001"
        seq = int(last.split("-")[1]) + 1
        return f"INV-{seq:06d}"

    # ── Internal ────────────────────────────────────────

    @staticmethod
    def _map_row(r) -> InvoiceRecord:
        return InvoiceRecord(
            id=int(r.id),
            lease_id=int(r.lease_id),
            invoice_number=str(r.invoice_number),
            issue_date=r.issue_date,
            due_date=r.due_date,
            amount=Decimal(str(r.amount)),
            invoice_status=str(r.invoice_status),
            tenant_first_name=str(r.tenant_first_name) if r.tenant_first_name else None,
            tenant_last_name=str(r.tenant_last_name) if r.tenant_last_name else None,
            apartment_number=str(r.apartment_number) if r.apartment_number else None,
        )