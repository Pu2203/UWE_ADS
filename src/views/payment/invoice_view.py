"""Invoice view — dialog to display invoice details and record a payment.
Author: Onel - 23036364
"""
from __future__ import annotations

from datetime import date
from decimal import Decimal

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDateEdit,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QVBoxLayout,
)

from src.presenters.payment_presenter import InvoiceDisplayRow
from src.services.payment_service import RecordPaymentData


class InvoiceView(QDialog):
    """Shows invoice details and provides a form to record a payment."""

    def __init__(
        self,
        invoice: InvoiceDisplayRow,
        invoice_id: int,
        invoice_amount: Decimal,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._invoice_id = invoice_id
        self._invoice_amount = invoice_amount
        self.setWindowTitle(f"Invoice — {invoice.invoice_number}")
        self.setMinimumWidth(440)
        self._build_ui(invoice)

    # ── Build ───────────────────────────────────────────

    def _build_ui(self, inv: InvoiceDisplayRow) -> None:
        layout = QVBoxLayout(self)

        # Invoice summary
        summary = QFormLayout()
        summary.setSpacing(8)

        def info_row(label: str, value: str) -> None:
            summary.addRow(QLabel(f"<b>{label}</b>"), QLabel(value))

        info_row("Invoice #", inv.invoice_number)
        info_row("Tenant", inv.tenant_name)
        info_row("Apartment", inv.apartment)
        info_row("Issue Date", inv.issue_date)
        info_row("Due Date", inv.due_date)
        info_row("Amount", inv.amount)
        info_row("Status", inv.status)

        layout.addLayout(summary)

        # Separator
        sep = QLabel("")
        sep.setFixedHeight(1)
        sep.setStyleSheet("background-color: #ccc;")
        layout.addWidget(sep)

        heading = QLabel("<b>Record Payment</b>")
        heading.setAlignment(Qt.AlignmentFlag.AlignLeft)
        layout.addWidget(heading)

        # Payment form
        form = QFormLayout()
        form.setSpacing(10)

        self._amount_spin = QDoubleSpinBox()
        self._amount_spin.setRange(0.01, 999999.99)
        self._amount_spin.setDecimals(2)
        self._amount_spin.setPrefix("£ ")
        self._amount_spin.setValue(float(self._invoice_amount))
        form.addRow("Amount *", self._amount_spin)

        self._method_combo = QComboBox()
        for code, label in [
            ("BANK_TRANSFER", "Bank Transfer"),
            ("CARD", "Card"),
            ("CASH", "Cash"),
            ("OTHER", "Other"),
        ]:
            self._method_combo.addItem(label, userData=code)
        form.addRow("Method *", self._method_combo)

        self._date_edit = QDateEdit()
        self._date_edit.setCalendarPopup(True)
        self._date_edit.setDate(date.today())
        form.addRow("Payment Date", self._date_edit)

        self._reference_input = QLineEdit()
        self._reference_input.setPlaceholderText("e.g. TXN-12345")
        form.addRow("Reference", self._reference_input)

        layout.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._on_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    # ── Validation ──────────────────────────────────────

    def _on_accept(self) -> None:
        if self._amount_spin.value() <= 0:
            QMessageBox.warning(self, "Validation", "Amount must be greater than zero.")
            return
        self.accept()

    # ── Data read-back ──────────────────────────────────

    def get_payment_data(self) -> RecordPaymentData:
        return RecordPaymentData(
            invoice_id=self._invoice_id,
            amount=Decimal(str(self._amount_spin.value())),
            payment_method=self._method_combo.currentData(),
            payment_date=self._date_edit.date().toPython(),
            reference_no=self._reference_input.text().strip() or None,
        )