"""Author: Quang - 25037726"""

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

from src.core.enums import ApartmentStatus
from src.services.apartment_service import ApartmentRow

_STATUS_COLORS: dict[str, QColor] = {
    "AVAILABLE": QColor("#d4edda"),
    "OCCUPIED": QColor("#cce5ff"),
    "MAINTENANCE": QColor("#fff3cd"),
    "INACTIVE": QColor("#f5f5f5"),
}

_APARTMENT_TYPE_OPTIONS: list[tuple[str, str]] = [
    ("Apartment", "APARTMENT"),
    ("Flat Shared", "FLAT_SHARED"),
    ("Flat", "FLAT"),
    ("Studio", "STUDIO"),
]

_APARTMENT_TYPE_LABELS: dict[str, str] = {
    "APARTMENT": "Apartment",
    "FLAT_SHARED": "Flat Shared",
    "FLAT": "Flat",
    "STUDIO": "Studio",
}

_COLUMNS = [
    "Unit #",
    "Building",
    "City",
    "Type",
    "Beds",
    "Baths",
    "Max Tenancy",
    "Available Tenancy",
    "Sq Ft",
    "Rent/mo",
    "Status",
    "View",
]
_STATUS_COLUMN_INDEX = _COLUMNS.index("Status")


class ApartmentListView(QWidget):
    add_requested = Signal()
    view_requested = Signal(int)    # apartment id
    edit_requested = Signal(int)    # apartment id
    delete_requested = Signal(int)  # apartment id
    filter_changed = Signal(object, object, object, str)  # city_id, type, status, search

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._row_ids: list[int] = []
        self._allow_edit_delete = True
        self._build_ui()

    # ------------------------------------------------------------------ #
    # Build                                                                #
    # ------------------------------------------------------------------ #

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(10)

        # ── Title ──────────────────────────────────────────────────────
        title = QLabel("Apartments")
        title.setStyleSheet("font-size: 18px; font-weight: bold;")
        layout.addWidget(title)

        # ── Filter bar ─────────────────────────────────────────────────
        filter_bar = QHBoxLayout()
        filter_bar.setSpacing(8)

        self._search_input = QLineEdit()
        self._search_input.setPlaceholderText("Search unit, building or address…")
        self._search_input.setClearButtonEnabled(True)
        self._search_input.textChanged.connect(self._emit_filter)
        filter_bar.addWidget(self._search_input, stretch=3)

        self._city_combo = QComboBox()
        self._city_combo.setMinimumWidth(130)
        self._city_combo.currentIndexChanged.connect(self._emit_filter)
        filter_bar.addWidget(QLabel("City:"))
        filter_bar.addWidget(self._city_combo)

        self._type_combo = QComboBox()
        self._type_combo.setMinimumWidth(130)
        self._type_combo.addItem("All Types", userData=None)
        for label, code in _APARTMENT_TYPE_OPTIONS:
            self._type_combo.addItem(label, userData=code)
        self._type_combo.currentIndexChanged.connect(self._emit_filter)
        filter_bar.addWidget(QLabel("Type:"))
        filter_bar.addWidget(self._type_combo)

        self._status_combo = QComboBox()
        self._status_combo.setMinimumWidth(130)
        self._status_combo.addItem("All Statuses", userData=None)
        for apt_status in ApartmentStatus:
            self._status_combo.addItem(apt_status.label, userData=apt_status.value)
        self._status_combo.currentIndexChanged.connect(self._emit_filter)
        filter_bar.addWidget(QLabel("Status:"))
        filter_bar.addWidget(self._status_combo)

        layout.addLayout(filter_bar)

        # ── Action buttons ─────────────────────────────────────────────
        action_bar = QHBoxLayout()
        action_bar.setSpacing(8)

        self._add_btn = QPushButton("+ Add Apartment")
        self._add_btn.clicked.connect(self.add_requested)
        action_bar.addWidget(self._add_btn)

        self._refresh_btn = QPushButton("Refresh")
        self._refresh_btn.clicked.connect(self._emit_filter)
        action_bar.addWidget(self._refresh_btn)

        self._edit_btn = QPushButton("Edit")
        self._edit_btn.setEnabled(False)
        self._edit_btn.clicked.connect(self._on_edit_clicked)
        action_bar.addWidget(self._edit_btn)

        self._delete_btn = QPushButton("Delete")
        self._delete_btn.setEnabled(False)
        self._delete_btn.clicked.connect(self._on_delete_clicked)
        action_bar.addWidget(self._delete_btn)

        spacer = QWidget()
        spacer.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        action_bar.addWidget(spacer)

        self._count_label = QLabel("")
        action_bar.addWidget(self._count_label)

        layout.addLayout(action_bar)

        # ── Table ──────────────────────────────────────────────────────
        self._table = QTableWidget(0, len(_COLUMNS))
        self._table.setHorizontalHeaderLabels(_COLUMNS)
        self._table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._table.setAlternatingRowColors(True)
        self._table.verticalHeader().setVisible(False)
        self._table.horizontalHeader().setStretchLastSection(False)
        self._table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.ResizeToContents
        )
        self._table.horizontalHeader().setSectionResizeMode(
            len(_COLUMNS) - 1,
            QHeaderView.ResizeMode.ResizeToContents,
        )
        self._table.itemSelectionChanged.connect(self._on_selection_changed)
        self._table.doubleClicked.connect(self._on_row_double_clicked)

        layout.addWidget(self._table)

    # ------------------------------------------------------------------ #
    # Public API — called by controller                                   #
    # ------------------------------------------------------------------ #

    def set_cities(self, cities: list[tuple[int, str]]) -> None:
        """Populate (or refresh) the city filter combo."""
        self._city_combo.blockSignals(True)
        self._city_combo.clear()
        self._city_combo.addItem("All Cities", userData=None)
        for city_id, city_name in cities:
            self._city_combo.addItem(city_name, userData=city_id)
        self._city_combo.blockSignals(False)

    def load_data(self, rows: list[ApartmentRow]) -> None:
        """Replace table contents with the given rows."""
        self._row_ids = []
        self._table.setRowCount(len(rows))
        for r, apt in enumerate(rows):
            self._row_ids.append(apt.id)
            type_label = _type_label(apt.apartment_type)
            status_label = _status_label(apt.status)
            values = [
                apt.unit_number,
                apt.building_name,
                apt.city_name,
                type_label,
                str(apt.bedrooms),
                str(apt.bathrooms),
                str(apt.max_tenants),
                str(apt.available_tenants),
                f"{apt.square_feet:,}",
                f"£{apt.monthly_rent:,.2f}",
                status_label,
            ]
            bg = _STATUS_COLORS.get(apt.status)
            for c, val in enumerate(values):
                item = QTableWidgetItem(val)
                item.setTextAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
                if bg and c == _STATUS_COLUMN_INDEX:
                    item.setBackground(bg)
                self._table.setItem(r, c, item)

            view_btn = QPushButton("View")
            view_btn.clicked.connect(lambda _, apartment_id=apt.id: self.view_requested.emit(apartment_id))
            self._table.setCellWidget(r, len(_COLUMNS) - 1, view_btn)

        self._count_label.setText(f"{len(rows)} apartment{'s' if len(rows) != 1 else ''}")
        self._on_selection_changed()

    def set_edit_delete_enabled(self, enabled: bool) -> None:
        self._allow_edit_delete = bool(enabled)
        self._on_selection_changed()

    # ------------------------------------------------------------------ #
    # Internal helpers                                                     #
    # ------------------------------------------------------------------ #

    def _selected_id(self) -> int | None:
        rows = self._table.selectedItems()
        if not rows:
            return None
        row = self._table.currentRow()
        if 0 <= row < len(self._row_ids):
            return self._row_ids[row]
        return None

    def _on_selection_changed(self) -> None:
        has_selection = self._selected_id() is not None
        self._edit_btn.setEnabled(self._allow_edit_delete and has_selection)
        self._delete_btn.setEnabled(self._allow_edit_delete and has_selection)

    def _on_edit_clicked(self) -> None:
        apt_id = self._selected_id()
        if apt_id is not None:
            self.edit_requested.emit(apt_id)

    def _on_delete_clicked(self) -> None:
        apt_id = self._selected_id()
        if apt_id is not None:
            self.delete_requested.emit(apt_id)

    def _on_row_double_clicked(self) -> None:
        apt_id = self._selected_id()
        if apt_id is not None:
            self.view_requested.emit(apt_id)

    def _emit_filter(self, *_) -> None:
        self.filter_changed.emit(
            self._city_combo.currentData(),
            self._type_combo.currentData(),
            self._status_combo.currentData(),
            self._search_input.text(),
        )


# ── Pure helpers ────────────────────────────────────────────────────────────

def _type_label(value: str) -> str:
    return _APARTMENT_TYPE_LABELS.get(value, value or "—")


def _status_label(value: str) -> str:
    try:
        return ApartmentStatus(value).label
    except ValueError:
        return value or "—"
