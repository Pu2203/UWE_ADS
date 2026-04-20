"""Payment service — record payments, reconcile invoice status, queries.

Author: Onel - 23036364
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from src.core.exceptions import NotFoundError, OperationNotAllowedError, ValidationError
from src.database.session_manager import get_session
from src.repositories.invoice_repository import InvoiceRepository
from src.repositories.payment_repository import PaymentRecord, PaymentRepository


VALID_METHODS = {"CASH", "BANK_TRANSFER", "CARD", "OTHER"}


@dataclass
class RecordPaymentData:
    invoice_id: int
    amount: Decimal
    payment_method: str
    payment_date: date | None = None
    reference_no: str | None = None
    recorded_by_employee_id: int | None = None


class PaymentService:
    """Business logic for the payment lifecycle."""

    # ── Record a payment ────────────────────────────────

    def record_payment(self, data: RecordPaymentData) -> int:
        """Validate, persist a payment, and reconcile the invoice status.

        Returns the new payment ID.
        """
        if data.amount <= 0:
            raise ValidationError("Payment amount must be greater than zero")
        if data.payment_method not in VALID_METHODS:
            raise ValidationError(
                f"Invalid payment method '{data.payment_method}'. "
                f"Must be one of: {', '.join(sorted(VALID_METHODS))}"
            )

        pay_date = data.payment_date or date.today()

        with get_session() as session:
            inv_repo = InvoiceRepository(session)
            pay_repo = PaymentRepository(session)

            invoice = inv_repo.get_by_id(data.invoice_id)
            if invoice is None:
                raise NotFoundError(f"Invoice {data.invoice_id} not found")
            if invoice.invoice_status in ("PAID", "CANCELLED"):
                raise OperationNotAllowedError(
                    f"Cannot pay invoice with status '{invoice.invoice_status}'"
                )

            payment_id = pay_repo.create(
                invoice_id=data.invoice_id,
                recorded_by_employee_id=data.recorded_by_employee_id,
                payment_date=pay_date,
                amount=data.amount,
                payment_method=data.payment_method,
                reference_no=data.reference_no,
            )

            # Reconcile invoice status
            total_paid = inv_repo.get_total_paid(data.invoice_id)
            if total_paid >= invoice.amount:
                inv_repo.update_status(data.invoice_id, "PAID")
                pay_repo.resolve_late_payment_events(data.invoice_id)
            elif total_paid > 0:
                inv_repo.update_status(data.invoice_id, "PARTIALLY_PAID")

            return payment_id

    # ── Queries ─────────────────────────────────────────

    def list_payments(
        self,
        invoice_id: int | None = None,
        status: str | None = None,
        method: str | None = None,
        search: str | None = None,
    ) -> list[PaymentRecord]:
        with get_session() as session:
            repo = PaymentRepository(session)
            return repo.list_all(
                invoice_id=invoice_id,
                status=status,
                method=method,
                search=search,
            )

    def get_payment(self, payment_id: int) -> PaymentRecord:
        with get_session() as session:
            repo = PaymentRepository(session)
            record = repo.get_by_id(payment_id)
            if record is None:
                raise NotFoundError(f"Payment {payment_id} not found")
            return record

    def get_invoice(self, invoice_id: int):
        """Convenience wrapper for controllers that need invoice data."""
        with get_session() as session:
            repo = InvoiceRepository(session)
            record = repo.get_by_id(invoice_id)
            if record is None:
                raise NotFoundError(f"Invoice {invoice_id} not found")
            return record

    def list_invoices(
        self,
        status: str | None = None,
        lease_id: int | None = None,
        search: str | None = None,
    ):
        with get_session() as session:
            repo = InvoiceRepository(session)
            return repo.list_all(status=status, lease_id=lease_id, search=search)

    def refund_payment(self, payment_id: int) -> None:
        """Mark a successful payment as REFUNDED and reconcile the invoice."""
        with get_session() as session:
            pay_repo = PaymentRepository(session)
            payment = pay_repo.get_by_id(payment_id)
            if payment is None:
                raise NotFoundError(f"Payment {payment_id} not found")
            if payment.payment_status != "SUCCESS":
                raise OperationNotAllowedError(
                    f"Only successful payments can be refunded (current: {payment.payment_status})"
                )

            pay_repo.update_status(payment_id, "REFUNDED")

            # Re-check invoice status after refund
            inv_repo = InvoiceRepository(session)
            invoice = inv_repo.get_by_id(payment.invoice_id)
            if invoice is None:
                return
            total_paid = inv_repo.get_total_paid(payment.invoice_id)
            if total_paid <= 0:
                inv_repo.update_status(payment.invoice_id, "ISSUED")
            elif total_paid < invoice.amount:
                inv_repo.update_status(payment.invoice_id, "PARTIALLY_PAID")