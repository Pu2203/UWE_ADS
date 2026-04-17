"""Tenant list view — table with search, add/edit/deactivate.
Author: <YOUR NAME> - <YOUR STUDENT ID>
"""
from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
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

from src.services.tenant_service import TenantRow

_STATUS_COLORS: dict[str, QColor] = {
    "ACTIVE": QColor("#d4edda"),
    "INACTIVE": QColor("#f5f5f5"),
    "BLACKLISTED": QColor("#f8d7da"),
}

_COLUMNS = ["ID", "First Name", "Last Name", "Email", "Phone", "Occupation", "Status"]


class TenantListView(QWidget):
    add_requested = Signal()
    edit_requested = Signal(int)
    delete_requested = Signal(int)
    search_changed = Signal(str)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._row_ids: list[int] = []
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(10)

        title = QLabel("Tenants")
        title.setStyleSheet("font-size: 18px; font-weight: bold;")
        layout.addWidget(title)

        # ── Search bar ──
        search_bar = QHBoxLayout()
        self._search_input = QLineEdit()
        self._search_input.setPlaceholderText("Search by name…")
        self._search_input.setClearButtonEnabled(True)
        self._search_input.textChanged.connect(self.search_changed.emit)
        search_bar.addWidget(self._search_input)
        layout.addLayout(search_bar)

        # ── Action buttons ──
        action_bar = QHBoxLayout()
        action_bar.setSpacing(8)

        self._add_btn = QPushButton("+ Add Tenant")
        self._add_btn.clicked.connect(self.add_requested)
        action_bar.addWidget(self._add_btn)

        self._edit_btn = QPushButton("Edit")
        self._edit_btn.setEnabled(False)
        self._edit_btn.clicked.connect(self._on_edit_clicked)
        action_bar.addWidget(self._edit_btn)

        self._delete_btn = QPushButton("Deactivate")
        self._delete_btn.setEnabled(False)
        self._delete_btn.clicked.connect(self._on_delete_clicked)
        action_bar.addWidget(self._delete_btn)

        spacer = QWidget()
        spacer.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        action_bar.addWidget(spacer)

        self._count_label = QLabel("")
        action_bar.addWidget(self._count_label)

        layout.addLayout(action_bar)

        # ── Table ──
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
        self._table.doubleClicked.connect(self._on_edit_clicked)
        layout.addWidget(self._table)

    # ── Public API ──

    def load_data(self, rows: list[TenantRow]) -> None:
        self._row_ids = []
        self._table.setRowCount(len(rows))
        for r, tenant in enumerate(rows):
            self._row_ids.append(tenant.id)
            values = [
                str(tenant.id),
                tenant.first_name,
                tenant.last_name,
                tenant.email,
                tenant.phone or "—",
                tenant.occupation or "—",
                tenant.status,
            ]
            bg = _STATUS_COLORS.get(tenant.status)
            for c, val in enumerate(values):
                item = QTableWidgetItem(val)
                item.setTextAlignment(
                    Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft
                )
                if bg and c == len(values) - 1:
                    item.setBackground(bg)
                self._table.setItem(r, c, item)

        self._count_label.setText(
            f"{len(rows)} tenant{'s' if len(rows) != 1 else ''}"
        )
        self._on_selection_changed()

    # ── Internal ──

    def _selected_id(self) -> int | None:
        if not self._table.selectedItems():
            return None
        row = self._table.currentRow()
        if 0 <= row < len(self._row_ids):
            return self._row_ids[row]
        return None

    def _on_selection_changed(self) -> None:
        has = self._selected_id() is not None
        self._edit_btn.setEnabled(has)
        self._delete_btn.setEnabled(has)

    def _on_edit_clicked(self) -> None:
        tid = self._selected_id()
        if tid is not None:
            self.edit_requested.emit(tid)

    def _on_delete_clicked(self) -> None:
        tid = self._selected_id()
        if tid is not None:
            self.delete_requested.emit(tid)