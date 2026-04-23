from __future__ import annotations

from PySide6.QtCore import Qt, Signal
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

from src.presenters.tenant_presenter import format_optional
from src.presenters.tenant_presenter import format_tenant_status
from src.services.tenant_service import TenantRow

_STATUS_OPTIONS: list[tuple[str, str | None]] = [
    ("All Statuses", None),
    ("Active", "ACTIVE"),
    ("Inactive", "INACTIVE"),
    ("Blacklisted", "BLACKLISTED"),
]

_COLUMNS = [
    "Name",
    "Email",
    "Phone",
    "Occupation",
    "Status",
    "Active Leases",
    "Complaints",
    "View",
]


class TenantListView(QWidget):
    add_requested = Signal()
    view_requested = Signal(int)
    edit_requested = Signal(int)
    deactivate_requested = Signal(int)
    reactivate_requested = Signal(int)
    blacklist_requested = Signal(int)
    filter_changed = Signal(str, object)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._rows: list[TenantRow] = []
        self._can_manage = False
        self._can_blacklist = False
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(10)

        title = QLabel("Tenants")
        title.setStyleSheet("font-size: 18px; font-weight: bold;")
        layout.addWidget(title)

        filter_bar = QHBoxLayout()
        filter_bar.setSpacing(8)

        self._search_input = QLineEdit()
        self._search_input.setPlaceholderText("Search name, email or phone…")
        self._search_input.setClearButtonEnabled(True)
        self._search_input.textChanged.connect(self._emit_filter)
        filter_bar.addWidget(self._search_input, stretch=3)

        self._status_combo = QComboBox()
        for label, value in _STATUS_OPTIONS:
            self._status_combo.addItem(label, userData=value)
        self._status_combo.currentIndexChanged.connect(self._emit_filter)
        filter_bar.addWidget(QLabel("Status:"))
        filter_bar.addWidget(self._status_combo)

        layout.addLayout(filter_bar)

        action_bar = QHBoxLayout()
        action_bar.setSpacing(8)

        self._add_btn = QPushButton("+ Add Tenant")
        self._add_btn.clicked.connect(self.add_requested)
        action_bar.addWidget(self._add_btn)

        self._edit_btn = QPushButton("Edit")
        self._edit_btn.setEnabled(False)
        self._edit_btn.clicked.connect(self._on_edit_clicked)
        action_bar.addWidget(self._edit_btn)

        self._deactivate_btn = QPushButton("Deactivate")
        self._deactivate_btn.setEnabled(False)
        self._deactivate_btn.clicked.connect(self._on_deactivate_clicked)
        action_bar.addWidget(self._deactivate_btn)

        self._reactivate_btn = QPushButton("Reactivate")
        self._reactivate_btn.setEnabled(False)
        self._reactivate_btn.clicked.connect(self._on_reactivate_clicked)
        action_bar.addWidget(self._reactivate_btn)

        self._blacklist_btn = QPushButton("Blacklist")
        self._blacklist_btn.setEnabled(False)
        self._blacklist_btn.clicked.connect(self._on_blacklist_clicked)
        action_bar.addWidget(self._blacklist_btn)

        spacer = QWidget()
        spacer.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        action_bar.addWidget(spacer)

        self._count_label = QLabel("")
        action_bar.addWidget(self._count_label)
        layout.addLayout(action_bar)

        self._table = QTableWidget(0, len(_COLUMNS))
        self._table.setHorizontalHeaderLabels(_COLUMNS)
        self._table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._table.setAlternatingRowColors(True)
        self._table.verticalHeader().setVisible(False)
        self._table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self._table.horizontalHeader().setStretchLastSection(False)
        self._table.itemSelectionChanged.connect(self._on_selection_changed)
        self._table.doubleClicked.connect(self._on_double_clicked)
        layout.addWidget(self._table)

    def load_data(self, rows: list[TenantRow]) -> None:
        self._rows = list(rows)
        self._table.setRowCount(len(rows))
        for row_index, row in enumerate(rows):
            values = [
                row.full_name,
                row.email,
                format_optional(row.phone),
                format_optional(row.occupation),
                format_tenant_status(row.status),
                str(row.active_lease_count),
                str(row.complaint_count),
            ]
            for col_index, value in enumerate(values):
                item = QTableWidgetItem(value)
                item.setTextAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
                self._table.setItem(row_index, col_index, item)

            view_btn = QPushButton("View")
            view_btn.clicked.connect(lambda _, tenant_id=row.id: self.view_requested.emit(tenant_id))
            self._table.setCellWidget(row_index, len(_COLUMNS) - 1, view_btn)

        self._count_label.setText(f"{len(rows)} tenant{'s' if len(rows) != 1 else ''}")
        self._on_selection_changed()

    def set_permissions(self, can_manage: bool, can_blacklist: bool) -> None:
        self._can_manage = bool(can_manage)
        self._can_blacklist = bool(can_blacklist)
        self._add_btn.setEnabled(self._can_manage)
        self._on_selection_changed()

    def selected_tenant_id(self) -> int | None:
        current_row = self._table.currentRow()
        if current_row < 0 or current_row >= len(self._rows):
            return None
        return self._rows[current_row].id

    def _selected_row(self) -> TenantRow | None:
        current_row = self._table.currentRow()
        if current_row < 0 or current_row >= len(self._rows):
            return None
        return self._rows[current_row]

    def _on_selection_changed(self) -> None:
        row = self._selected_row()
        has_selection = row is not None
        self._edit_btn.setEnabled(self._can_manage and has_selection)
        self._deactivate_btn.setEnabled(
            self._can_manage and has_selection and row is not None and row.status == "ACTIVE"
        )
        self._reactivate_btn.setEnabled(
            self._can_manage and has_selection and row is not None and row.status == "INACTIVE"
        )
        self._blacklist_btn.setEnabled(
            self._can_blacklist and has_selection and row is not None and row.status != "BLACKLISTED"
        )

    def _emit_filter(self, *_) -> None:
        self.filter_changed.emit(
            self._search_input.text(),
            self._status_combo.currentData(),
        )

    def _on_edit_clicked(self) -> None:
        tenant_id = self.selected_tenant_id()
        if tenant_id is not None:
            self.edit_requested.emit(tenant_id)

    def _on_deactivate_clicked(self) -> None:
        tenant_id = self.selected_tenant_id()
        if tenant_id is not None:
            self.deactivate_requested.emit(tenant_id)

    def _on_reactivate_clicked(self) -> None:
        tenant_id = self.selected_tenant_id()
        if tenant_id is not None:
            self.reactivate_requested.emit(tenant_id)

    def _on_blacklist_clicked(self) -> None:
        tenant_id = self.selected_tenant_id()
        if tenant_id is not None:
            self.blacklist_requested.emit(tenant_id)

    def _on_double_clicked(self) -> None:
        if not self._can_manage:
            return
        tenant_id = self.selected_tenant_id()
        if tenant_id is not None:
            self.edit_requested.emit(tenant_id)
