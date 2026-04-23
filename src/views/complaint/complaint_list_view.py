"""Complaint list view — table with status filter and status updates.
Author: <YOUR NAME> - <YOUR STUDENT ID>
"""
from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QSizePolicy,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from src.services.complaint_service import ComplaintRow

_STATUS_COLORS: dict[str, QColor] = {
    "OPEN": QColor("#fff3cd"),
    "IN_PROGRESS": QColor("#cce5ff"),
    "RESOLVED": QColor("#d4edda"),
    "CLOSED": QColor("#f5f5f5"),
}

_COLUMNS = ["ID", "Tenant ID", "Apartment ID", "Description", "Submitted", "Status"]


class ComplaintListView(QWidget):
    status_change_requested = Signal(int, str)
    filter_changed = Signal(str)
    add_requested = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._row_ids: list[int] = []
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(10)

        title = QLabel("Complaints")
        title.setStyleSheet("font-size: 18px; font-weight: bold;")
        layout.addWidget(title)

        # ── Filter bar ──
        filter_bar = QHBoxLayout()
        filter_bar.setSpacing(8)

        self._status_combo = QComboBox()
        self._status_combo.setMinimumWidth(150)
        self._status_combo.addItem("All Statuses", userData="ALL")
        for s in ("OPEN", "IN_PROGRESS", "RESOLVED", "CLOSED"):
            self._status_combo.addItem(s.replace("_", " ").title(), userData=s)
        self._status_combo.currentIndexChanged.connect(self._emit_filter)
        filter_bar.addWidget(QLabel("Filter:"))
        filter_bar.addWidget(self._status_combo)

        spacer = QWidget()
        spacer.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        filter_bar.addWidget(spacer)

        self._count_label = QLabel("")
        filter_bar.addWidget(self._count_label)

        layout.addLayout(filter_bar)

        # ── Action bar ──
        action_bar = QHBoxLayout()
        action_bar.setSpacing(8)

        self._add_btn = QPushButton("+ Submit Complaint")
        self._add_btn.clicked.connect(self.add_requested)
        action_bar.addWidget(self._add_btn)

        self._set_status_combo = QComboBox()
        self._set_status_combo.setMinimumWidth(150)
        self._set_status_combo.addItem("— Change Status To —", userData=None)
        for s in ("IN_PROGRESS", "RESOLVED", "CLOSED"):
            self._set_status_combo.addItem(s.replace("_", " ").title(), userData=s)
        action_bar.addWidget(self._set_status_combo)

        self._apply_btn = QPushButton("Apply")
        self._apply_btn.setEnabled(False)
        self._apply_btn.clicked.connect(self._on_apply_status)
        action_bar.addWidget(self._apply_btn)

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
        layout.addWidget(self._table)

    # ── Public API ──

    def load_data(self, rows: list[ComplaintRow]) -> None:
        self._row_ids = []
        self._table.setRowCount(len(rows))
        for r, comp in enumerate(rows):
            self._row_ids.append(comp.id)
            values = [
                str(comp.id),
                str(comp.tenant_id),
                str(comp.apartment_id) if comp.apartment_id else "—",
                comp.description[:80] + "…" if len(comp.description) > 80 else comp.description,
                str(comp.date_submitted),
                comp.status,
            ]
            bg = _STATUS_COLORS.get(comp.status)
            for c, val in enumerate(values):
                item = QTableWidgetItem(val)
                item.setTextAlignment(
                    Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft
                )
                if bg and c == len(values) - 1:
                    item.setBackground(bg)
                self._table.setItem(r, c, item)

        self._count_label.setText(
            f"{len(rows)} complaint{'s' if len(rows) != 1 else ''}"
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
        self._apply_btn.setEnabled(self._selected_id() is not None)

    def _on_apply_status(self) -> None:
        cid = self._selected_id()
        new_status = self._set_status_combo.currentData()
        if cid is not None and new_status is not None:
            self.status_change_requested.emit(cid, new_status)

    def _emit_filter(self, *_) -> None:
        self.filter_changed.emit(self._status_combo.currentData())