"""Receipt view — read-only dialog showing payment receipt details.
Author: Onel - 23036364
"""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QVBoxLayout,
)

from src.presenters.payment_presenter import ReceiptDisplay


class ReceiptView(QDialog):
    """Read-only receipt display dialog."""

    def __init__(self, receipt: ReceiptDisplay, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"Receipt — {receipt.receipt_number}")
        self.setMinimumWidth(400)
        self._build_ui(receipt)

    def _build_ui(self, r: ReceiptDisplay) -> None:
        layout = QVBoxLayout(self)

        heading = QLabel(f"<h2>Payment Receipt</h2>")
        heading.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(heading)

        sub = QLabel(f"<i>{r.receipt_number}</i>")
        sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(sub)

        sep = QLabel("")
        sep.setFixedHeight(1)
        sep.setStyleSheet("background-color: #ccc;")
        layout.addWidget(sep)

        form = QFormLayout()
        form.setSpacing(8)

        def row(label: str, value: str) -> None:
            form.addRow(QLabel(f"<b>{label}</b>"), QLabel(value))

        row("Invoice #", r.invoice_number)
        row("Tenant", r.tenant_name)
        row("Apartment", r.apartment)
        row("Payment Date", r.payment_date)
        row("Amount Paid", r.amount)
        row("Method", r.method)
        row("Reference", r.reference)

        layout.addLayout(form)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)