"""Payment list view — table with filter bar and action buttons.
Author: Onel - 23036364
"""
from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPushButton,
    QSizePolicy,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from src.presenters.payment_presenter import PaymentDisplayRow

_STATUS_COLORS: dict[str, QColor] = {
    "Success": QColor("#d4edda"),
    "Pending": QColor("#fff3cd"),
    "Failed": QColor("#f8d7da"),
    "Refunded": QColor("#cce5ff"),
}

_COLUMNS = [
    "Invoice #",
    "Tenant",
    "Date",
    "Amount",
    "Method",
    "Status",
    "Reference",
]


class PaymentListView(QWidget):
    """Displays a filterable table of payment records."""

    add_requested = Signal()
    view_receipt_requested = Signal(int)   # payment id
    view_invoice_requested = Signal(int)   # payment id (controller resolves invoice)
    refund_requested = Signal(int)         # payment id
    filter_changed = Signal(object, object, str)  # status, method, search

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._row_ids: list[int] = []
        self._build_ui()

    # ── Build ───────────────────────────────────────────

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(10)

        title = QLabel("Payments")
        title.setStyleSheet("font-size: 18px; font-weight: bold;")
        layout.addWidget(title)

        # Filter bar
        filter_bar = QHBoxLayout()
        filter_bar.setSpacing(8)

        self._search_input = QLineEdit()
        self._search_input.setPlaceholderText("Search reference, invoice or tenant…")
        self._search_input.setClearButtonEnabled(True)
        self._search_input.textChanged.connect(self._emit_filter)
        filter_bar.addWidget(self._search_input, stretch=3)

        self._status_combo = QComboBox()
        self._status_combo.setMinimumWidth(130)
        self._status_combo.addItem("All Statuses", userData=None)
        for code, label in [
            ("SUCCESS", "Success"),
            ("PENDING", "Pending"),
            ("FAILED", "Failed"),
            ("REFUNDED", "Refunded"),
        ]:
            self._status_combo.addItem(label, userData=code)
        self._status_combo.currentIndexChanged.connect(self._emit_filter)
        filter_bar.addWidget(QLabel("Status:"))
        filter_bar.addWidget(self._status_combo)

        self._method_combo = QComboBox()
        self._method_combo.setMinimumWidth(130)
        self._method_combo.addItem("All Methods", userData=None)
        for code, label in [
            ("CASH", "Cash"),
            ("BANK_TRANSFER", "Bank Transfer"),
            ("CARD", "Card"),
            ("OTHER", "Other"),
        ]:
            self._method_combo.addItem(label, userData=code)
        self._method_combo.currentIndexChanged.connect(self._emit_filter)
        filter_bar.addWidget(QLabel("Method:"))
        filter_bar.addWidget(self._method_combo)

        layout.addLayout(filter_bar)

        # Action bar
        action_bar = QHBoxLayout()
        action_bar.setSpacing(8)

        self._add_btn = QPushButton("+ Record Payment")
        self._add_btn.clicked.connect(self.add_requested)
        action_bar.addWidget(self._add_btn)

        self._receipt_btn = QPushButton("View Receipt")
        self._receipt_btn.setEnabled(False)
        self._receipt_btn.clicked.connect(self._on_receipt_clicked)
        action_bar.addWidget(self._receipt_btn)

        self._refund_btn = QPushButton("Refund")
        self._refund_btn.setEnabled(False)
        self._refund_btn.clicked.connect(self._on_refund_clicked)
        action_bar.addWidget(self._refund_btn)

        spacer = QWidget()
        spacer.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        action_bar.addWidget(spacer)

        self._count_label = QLabel("")
        action_bar.addWidget(self._count_label)

        layout.addLayout(action_bar)

        # Table
        self._table = QTableWidget(0, len(_COLUMNS))
        self._table.setHorizontalHeaderLabels(_COLUMNS)
        self._table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._table.setAlternatingRowColors(True)
        self._table.verticalHeader().setVisible(False)
        self._table.horizontalHeader().setStretchLastSection(True)
        self._table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.ResizeToContents
        )
        self._table.itemSelectionChanged.connect(self._on_selection_changed)

        layout.addWidget(self._table)

    # ── Public API ──────────────────────────────────────

    def load_data(self, rows: list[PaymentDisplayRow]) -> None:
        self._row_ids = []
        self._table.setRowCount(len(rows))
        for r, pay in enumerate(rows):
            self._row_ids.append(pay.id)
            values = [
                pay.invoice_number,
                pay.tenant_name,
                pay.payment_date,
                pay.amount,
                pay.method,
                pay.status,
                pay.reference,
            ]
            bg = _STATUS_COLORS.get(pay.status)
            for c, val in enumerate(values):
                item = QTableWidgetItem(val)
                item.setTextAlignment(
                    Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft
                )
                if bg and c == 5:
                    item.setBackground(bg)
                self._table.setItem(r, c, item)

        self._count_label.setText(
            f"{len(rows)} payment{'s' if len(rows) != 1 else ''}"
        )
        self._on_selection_changed()

    # ── Internal ────────────────────────────────────────

    def _selected_id(self) -> int | None:
        if not self._table.selectedItems():
            return None
        row = self._table.currentRow()
        if 0 <= row < len(self._row_ids):
            return self._row_ids[row]
        return None

    def _on_selection_changed(self) -> None:
        has = self._selected_id() is not None
        self._receipt_btn.setEnabled(has)
        self._refund_btn.setEnabled(has)

    def _on_receipt_clicked(self) -> None:
        pid = self._selected_id()
        if pid is not None:
            self.view_receipt_requested.emit(pid)

    def _on_refund_clicked(self) -> None:
        pid = self._selected_id()
        if pid is not None:
            self.refund_requested.emit(pid)

    def _emit_filter(self, *_) -> None:
        self.filter_changed.emit(
            self._status_combo.currentData(),
            self._method_combo.currentData(),
            self._search_input.text(),
        )