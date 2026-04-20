"""Billing service — invoice generation, late-payment detection, receipts.

Author: Onel - 23036364
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import text

from src.core.exceptions import NotFoundError, OperationNotAllowedError
from src.database.session_manager import get_session
from src.repositories.invoice_repository import InvoiceRecord, InvoiceRepository
from src.repositories.payment_repository import PaymentRepository
from src.services.notification_service import NotificationService


@dataclass
class ReceiptData:
    receipt_number: str
    payment_date: date
    amount: Decimal
    payment_method: str
    reference_no: str | None
    invoice_number: str
    tenant_name: str
    apartment_number: str


class BillingService:
    """High-level billing operations that coordinate invoices, payments, and notifications."""

    # ── Invoice generation ──────────────────────────────

    def generate_invoice(
        self,
        lease_id: int,
        issue_date: date | None = None,
        due_date: date | None = None,
    ) -> int:
        """Create a new ISSUED invoice for a lease's monthly rent.

        If *issue_date* is not provided, today is used.
        If *due_date* is not provided, issue_date + 30 days is used.
        """
        if issue_date is None:
            issue_date = date.today()
        if due_date is None:
            due_date = issue_date + timedelta(days=30)

        with get_session() as session:
            row = session.execute(
                text(
                    "SELECT la.monthly_rent, la.lease_status "
                    "FROM lease_agreement la WHERE la.id = :lid"
                ),
                {"lid": lease_id},
            ).first()
            if row is None:
                raise NotFoundError(f"Lease {lease_id} not found")
            if str(row.lease_status) not in ("ACTIVE", "PENDING"):
                raise OperationNotAllowedError(
                    f"Cannot invoice lease with status '{row.lease_status}'"
                )

            repo = InvoiceRepository(session)
            inv_number = repo.next_invoice_number()
            invoice_id = repo.create(
                lease_id=lease_id,
                invoice_number=inv_number,
                issue_date=issue_date,
                due_date=due_date,
                amount=Decimal(str(row.monthly_rent)),
                invoice_status="ISSUED",
            )
            return invoice_id

    # ── Late-payment detection ──────────────────────────

    def detect_late_payments(self, as_of: date | None = None) -> list[InvoiceRecord]:
        """Find overdue invoices, mark them OVERDUE, create late_payment
        events and send notifications to relevant finance accounts.

        Returns the list of newly-detected overdue invoices.
        """
        if as_of is None:
            as_of = date.today()

        with get_session() as session:
            inv_repo = InvoiceRepository(session)
            pay_repo = PaymentRepository(session)

            overdue = inv_repo.get_overdue_invoices(as_of)
            newly_overdue: list[InvoiceRecord] = []

            for inv in overdue:
                if inv.invoice_status == "OVERDUE":
                    continue  # already flagged
                inv_repo.update_status(inv.id, "OVERDUE")
                days = (as_of - inv.due_date).days
                pay_repo.create_late_payment_event(inv.id, days_overdue=days)

                # Notify finance accounts
                finance_account_ids = self._get_finance_account_ids(session)
                if finance_account_ids:
                    NotificationService.send_notification(
                        notification_type="LATE_PAYMENT",
                        message=(
                            f"Invoice {inv.invoice_number} is {days} day(s) overdue "
                            f"(tenant: {inv.tenant_first_name} {inv.tenant_last_name}, "
                            f"apartment: {inv.apartment_number})."
                        ),
                        recipient_account_ids=finance_account_ids,
                        invoice_id=inv.id,
                        session=session,
                    )
                newly_overdue.append(inv)

            return newly_overdue

    # ── Receipt generation ──────────────────────────────

    def generate_receipt(self, payment_id: int) -> ReceiptData:
        """Build a receipt data object for a given payment."""
        with get_session() as session:
            pay_repo = PaymentRepository(session)
            payment = pay_repo.get_by_id(payment_id)
            if payment is None:
                raise NotFoundError(f"Payment {payment_id} not found")

            inv_repo = InvoiceRepository(session)
            invoice = inv_repo.get_by_id(payment.invoice_id)
            if invoice is None:
                raise NotFoundError(f"Invoice {payment.invoice_id} not found")

            tenant_name = " ".join(
                filter(None, [invoice.tenant_first_name, invoice.tenant_last_name])
            ) or "Unknown"

            return ReceiptData(
                receipt_number=f"REC-{payment.id:06d}",
                payment_date=payment.payment_date,
                amount=payment.amount,
                payment_method=payment.payment_method,
                reference_no=payment.reference_no,
                invoice_number=invoice.invoice_number,
                tenant_name=tenant_name,
                apartment_number=invoice.apartment_number or "—",
            )

    # ── Internal ────────────────────────────────────────

    @staticmethod
    def _get_finance_account_ids(session) -> list[int]:
        """Return account IDs of employees with the FINANCE role."""
        rows = session.execute(
            text(
                "SELECT ea.account_id "
                "FROM employee_account ea "
                "JOIN employee_role_assignment era ON era.employee_id = ea.employee_id "
                "JOIN role r ON r.id = era.role_id "
                "WHERE r.code = 'FINANCE'"
            )
        ).all()
        return [int(r.account_id) for r in rows]