"""Repository for Payment persistence operations.
Author: Onel - 23036364
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from sqlalchemy import text
from sqlalchemy.orm import Session


@dataclass
class PaymentRecord:
    id: int
    invoice_id: int
    recorded_by_employee_id: int | None
    payment_date: date
    amount: Decimal
    payment_method: str
    payment_status: str
    reference_no: str | None
    invoice_number: str | None = None
    tenant_name: str | None = None


class PaymentRepository:
    """Handles payment table persistence using raw SQL."""

    def __init__(self, session: Session) -> None:
        self._session = session

    # ── Queries ─────────────────────────────────────────

    def list_all(
        self,
        invoice_id: int | None = None,
        status: str | None = None,
        method: str | None = None,
        search: str | None = None,
    ) -> list[PaymentRecord]:
        query = (
            "SELECT p.id, p.invoice_id, p.recorded_by_employee_id, p.payment_date, "
            "p.amount, p.payment_method, p.payment_status, p.reference_no, "
            "i.invoice_number, "
            "CONCAT(tp.first_name, ' ', tp.last_name) AS tenant_name "
            "FROM payment p "
            "JOIN invoice i ON i.id = p.invoice_id "
            "JOIN lease_agreement la ON la.id = i.lease_id "
            "JOIN tenant_profile tp ON tp.tenant_id = la.tenant_id "
            "WHERE 1=1 "
        )
        params: dict[str, object] = {}

        if invoice_id is not None:
            query += "AND p.invoice_id = :invoice_id "
            params["invoice_id"] = invoice_id
        if status:
            query += "AND p.payment_status = :status "
            params["status"] = status
        if method:
            query += "AND p.payment_method = :method "
            params["method"] = method
        if search and search.strip():
            query += (
                "AND (p.reference_no LIKE :search "
                "OR i.invoice_number LIKE :search "
                "OR tp.first_name LIKE :search "
                "OR tp.last_name LIKE :search) "
            )
            params["search"] = f"%{search.strip()}%"

        query += "ORDER BY p.payment_date DESC"

        rows = self._session.execute(text(query), params).all()
        return [self._map_row(r) for r in rows]

    def get_by_id(self, payment_id: int) -> PaymentRecord | None:
        row = self._session.execute(
            text(
                "SELECT p.id, p.invoice_id, p.recorded_by_employee_id, p.payment_date, "
                "p.amount, p.payment_method, p.payment_status, p.reference_no, "
                "i.invoice_number, "
                "CONCAT(tp.first_name, ' ', tp.last_name) AS tenant_name "
                "FROM payment p "
                "JOIN invoice i ON i.id = p.invoice_id "
                "JOIN lease_agreement la ON la.id = i.lease_id "
                "JOIN tenant_profile tp ON tp.tenant_id = la.tenant_id "
                "WHERE p.id = :id"
            ),
            {"id": payment_id},
        ).first()
        if row is None:
            return None
        return self._map_row(row)

    def list_by_invoice(self, invoice_id: int) -> list[PaymentRecord]:
        return self.list_all(invoice_id=invoice_id)

    # ── Mutations ───────────────────────────────────────

    def create(
        self,
        invoice_id: int,
        recorded_by_employee_id: int | None,
        payment_date: date,
        amount: Decimal,
        payment_method: str,
        payment_status: str = "SUCCESS",
        reference_no: str | None = None,
    ) -> int:
        self._session.execute(
            text(
                "INSERT INTO payment "
                "(invoice_id, recorded_by_employee_id, payment_date, amount, "
                "payment_method, payment_status, reference_no) "
                "VALUES (:invoice_id, :employee_id, :payment_date, :amount, "
                ":payment_method, :payment_status, :reference_no)"
            ),
            {
                "invoice_id": invoice_id,
                "employee_id": recorded_by_employee_id,
                "payment_date": payment_date,
                "amount": float(amount),
                "payment_method": payment_method,
                "payment_status": payment_status,
                "reference_no": reference_no,
            },
        )
        return int(
            self._session.execute(text("SELECT LAST_INSERT_ID() AS id")).scalar_one()
        )

    def update_status(self, payment_id: int, new_status: str) -> None:
        self._session.execute(
            text("UPDATE payment SET payment_status = :status WHERE id = :id"),
            {"status": new_status, "id": payment_id},
        )

    # ── Late payment helpers ────────────────────────────

    def create_late_payment_event(
        self,
        invoice_id: int,
        days_overdue: int,
        status: str = "OPEN",
    ) -> int:
        self._session.execute(
            text(
                "INSERT INTO late_payment (invoice_id, days_overdue, status) "
                "VALUES (:invoice_id, :days_overdue, :status)"
            ),
            {
                "invoice_id": invoice_id,
                "days_overdue": days_overdue,
                "status": status,
            },
        )
        return int(
            self._session.execute(text("SELECT LAST_INSERT_ID() AS id")).scalar_one()
        )

    def resolve_late_payment_events(self, invoice_id: int) -> None:
        self._session.execute(
            text(
                "UPDATE late_payment SET status = 'RESOLVED' "
                "WHERE invoice_id = :invoice_id AND status != 'RESOLVED'"
            ),
            {"invoice_id": invoice_id},
        )

    # ── Internal ────────────────────────────────────────

    @staticmethod
    def _map_row(r) -> PaymentRecord:
        return PaymentRecord(
            id=int(r.id),
            invoice_id=int(r.invoice_id),
            recorded_by_employee_id=(
                int(r.recorded_by_employee_id) if r.recorded_by_employee_id else None
            ),
            payment_date=r.payment_date,
            amount=Decimal(str(r.amount)),
            payment_method=str(r.payment_method),
            payment_status=str(r.payment_status),
            reference_no=str(r.reference_no) if r.reference_no else None,
            invoice_number=str(r.invoice_number) if r.invoice_number else None,
            tenant_name=str(r.tenant_name) if r.tenant_name else None,
        )