"""Payment controller — wires PaymentListView to PaymentService / BillingService.
Author: Onel - 23036364
"""
from __future__ import annotations

from PySide6.QtWidgets import QDialog, QMessageBox

from src.core.exceptions import NotFoundError, OperationNotAllowedError, ValidationError
from src.core.session_state import SessionUser
from src.presenters.payment_presenter import (
    format_invoice_row,
    format_payment_row,
    format_receipt,
)
from src.services.billing_service import BillingService
from src.services.payment_service import PaymentService
from src.views.payment.invoice_view import InvoiceView
from src.views.payment.payment_list_view import PaymentListView
from src.views.payment.receipt_view import ReceiptView


class PaymentController:
    """Mediates between the payment views and services."""

    def __init__(self, user: SessionUser) -> None:
        self._user = user
        self._payment_service = PaymentService()
        self._billing_service = BillingService()
        self._view = PaymentListView()
        self._connect_signals()
        self._refresh()

    # ── Public ──────────────────────────────────────────

    def get_view(self) -> PaymentListView:
        return self._view

    # ── Signals ─────────────────────────────────────────

    def _connect_signals(self) -> None:
        self._view.add_requested.connect(self._on_add)
        self._view.view_receipt_requested.connect(self._on_view_receipt)
        self._view.refund_requested.connect(self._on_refund)
        self._view.filter_changed.connect(self._on_filter)

    # ── Refresh ─────────────────────────────────────────

    def _refresh(
        self,
        status: str | None = None,
        method: str | None = None,
        search: str = "",
    ) -> None:
        records = self._payment_service.list_payments(
            status=status,
            method=method,
            search=search or None,
        )
        display_rows = [format_payment_row(r) for r in records]
        self._view.load_data(display_rows)

    # ── Handlers ────────────────────────────────────────

    def _on_add(self) -> None:
        """Open invoice selection then record-payment dialog."""
        invoices = self._payment_service.list_invoices()
        if not invoices:
            QMessageBox.information(
                self._view, "No Invoices", "There are no invoices to pay."
            )
            return

        # For simplicity, show invoice picker as the first unpaid invoice
        payable = [i for i in invoices if i.invoice_status not in ("PAID", "CANCELLED")]
        if not payable:
            QMessageBox.information(
                self._view, "All Paid", "All invoices are already paid."
            )
            return

        inv = payable[0]
        display = format_invoice_row(inv)
        dialog = InvoiceView(
            invoice=display,
            invoice_id=inv.id,
            invoice_amount=inv.amount,
            parent=self._view,
        )
        if dialog.exec() == QDialog.DialogCode.Accepted:
            data = dialog.get_payment_data()
            data.recorded_by_employee_id = self._get_employee_id()
            try:
                self._payment_service.record_payment(data)
                self._refresh()
            except (ValidationError, NotFoundError, OperationNotAllowedError) as exc:
                QMessageBox.critical(self._view, "Error", str(exc))
            except Exception as exc:
                QMessageBox.critical(self._view, "Error", str(exc))

    def _on_view_receipt(self, payment_id: int) -> None:
        try:
            receipt_data = self._billing_service.generate_receipt(payment_id)
            display = format_receipt(receipt_data)
            dialog = ReceiptView(receipt=display, parent=self._view)
            dialog.exec()
        except NotFoundError as exc:
            QMessageBox.warning(self._view, "Not Found", str(exc))

    def _on_refund(self, payment_id: int) -> None:
        confirm = QMessageBox.question(
            self._view,
            "Confirm Refund",
            "Are you sure you want to refund this payment?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if confirm != QMessageBox.StandardButton.Yes:
            return
        try:
            self._payment_service.refund_payment(payment_id)
            self._refresh()
        except (NotFoundError, OperationNotAllowedError) as exc:
            QMessageBox.warning(self._view, "Cannot Refund", str(exc))
        except Exception as exc:
            QMessageBox.critical(self._view, "Error", str(exc))

    def _on_filter(
        self,
        status: str | None,
        method: str | None,
        search: str,
    ) -> None:
        records = self._payment_service.list_payments(
            status=status,
            method=method,
            search=search or None,
        )
        display_rows = [format_payment_row(r) for r in records]
        self._view.load_data(display_rows)

    # ── Helpers ─────────────────────────────────────────

    def _get_employee_id(self) -> int | None:
        """Resolve the current user's account ID for recorded_by_employee_id."""
        return self._user.id if self._user else None