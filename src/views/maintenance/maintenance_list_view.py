from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QGroupBox,
    QHeaderView,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from src.services.maintenance_service import MaintenanceRequestRow
from src.services.maintenance_service import WorkOrderRow


class MaintenanceListView(QWidget):
    create_requested = Signal()
    schedule_requested = Signal(int)
    resolve_requested = Signal(int)
    close_requested = Signal(int)
    request_selected = Signal(object)
    start_work_requested = Signal(int)
    complete_work_requested = Signal(int)
    add_work_log_requested = Signal(int)
    refresh_requested = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._request_ids: list[int] = []
        self._work_order_ids: list[int] = []
        self._request_rows: dict[int, MaintenanceRequestRow] = {}
        self._work_order_rows: dict[int, WorkOrderRow] = {}
        self._build_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(10)

        title = QLabel("Maintenance")
        title.setStyleSheet("font-size: 18px; font-weight: bold;")
        root.addWidget(title)

        actions = QHBoxLayout()
        actions.setSpacing(8)

        self._create_btn = QPushButton("+ Report Request")
        self._create_btn.clicked.connect(self.create_requested)
        actions.addWidget(self._create_btn)

        self._schedule_btn = QPushButton("Schedule")
        self._schedule_btn.setEnabled(False)
        self._schedule_btn.clicked.connect(self._on_schedule_clicked)
        actions.addWidget(self._schedule_btn)

        self._start_work_btn = QPushButton("Start Work")
        self._start_work_btn.setEnabled(False)
        self._start_work_btn.clicked.connect(self._on_start_work_clicked)
        actions.addWidget(self._start_work_btn)

        self._complete_work_btn = QPushButton("Complete Work")
        self._complete_work_btn.setEnabled(False)
        self._complete_work_btn.clicked.connect(self._on_complete_work_clicked)
        actions.addWidget(self._complete_work_btn)

        self._add_work_log_btn = QPushButton("Add Work Log")
        self._add_work_log_btn.setEnabled(False)
        self._add_work_log_btn.clicked.connect(self._on_add_work_log_clicked)
        actions.addWidget(self._add_work_log_btn)

        self._resolve_btn = QPushButton("Resolve")
        self._resolve_btn.setEnabled(False)
        self._resolve_btn.clicked.connect(self._on_resolve_clicked)
        actions.addWidget(self._resolve_btn)

        self._close_btn = QPushButton("Close")
        self._close_btn.setEnabled(False)
        self._close_btn.clicked.connect(self._on_close_clicked)
        actions.addWidget(self._close_btn)

        self._refresh_btn = QPushButton("Refresh")
        self._refresh_btn.clicked.connect(self.refresh_requested)
        actions.addWidget(self._refresh_btn)

        actions.addStretch(1)
        root.addLayout(actions)

        request_group = QGroupBox("Requests")
        request_layout = QVBoxLayout(request_group)
        self._request_table = QTableWidget(0, 9)
        self._request_table.setHorizontalHeaderLabels(
            [
                "ID",
                "Apartment",
                "Priority",
                "Status",
                "Reported",
                "Reported By Employee",
                "Scheduled",
                "Resolved",
                "Description",
            ]
        )
        self._request_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._request_table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self._request_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._request_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self._request_table.itemSelectionChanged.connect(self._on_request_selection_changed)
        self._request_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        request_layout.addWidget(self._request_table)

        work_group = QGroupBox("Work Orders")
        work_layout = QVBoxLayout(work_group)
        self._work_order_table = QTableWidget(0, 6)
        self._work_order_table.setHorizontalHeaderLabels(
            ["Work Order ID", "Request ID", "Assigned To", "Start", "End", "Status"]
        )
        self._work_order_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._work_order_table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self._work_order_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._work_order_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self._work_order_table.itemSelectionChanged.connect(self._on_work_order_selection_changed)
        self._work_order_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        work_layout.addWidget(self._work_order_table)

        split = QSplitter(Qt.Orientation.Vertical)
        split.addWidget(request_group)
        split.addWidget(work_group)
        split.setStretchFactor(0, 2)
        split.setStretchFactor(1, 1)
        split.setSizes([2, 1])
        root.addWidget(split)

    def load_requests(self, rows: list[MaintenanceRequestRow]) -> None:
        self._request_ids = []
        self._request_rows = {}
        self._request_table.setRowCount(len(rows))

        for row_index, row in enumerate(rows):
            self._request_ids.append(row.id)
            self._request_rows[row.id] = row

            values = [
                str(row.id),
                row.apartment_label,
                row.priority,
                row.request_status,
                str(row.date_reported),
                row.reporter_label or "—",
                str(row.scheduled_date) if row.scheduled_date is not None else "—",
                str(row.resolved_date) if row.resolved_date is not None else "—",
                row.description,
            ]
            for col_index, value in enumerate(values):
                item = QTableWidgetItem(value)
                item.setTextAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
                self._request_table.setItem(row_index, col_index, item)

        if rows:
            self._request_table.selectRow(0)

        self._on_request_selection_changed()

    def load_work_orders(self, rows: list[WorkOrderRow]) -> None:
        self._work_order_ids = []
        self._work_order_rows = {}
        self._work_order_table.setRowCount(len(rows))

        for row_index, row in enumerate(rows):
            self._work_order_ids.append(row.id)
            self._work_order_rows[row.id] = row

            values = [
                str(row.id),
                str(row.maintenance_request_id),
                str(row.assigned_to_employee_id),
                str(row.scheduled_start) if row.scheduled_start is not None else "—",
                str(row.scheduled_end) if row.scheduled_end is not None else "—",
                row.status,
            ]
            for col_index, value in enumerate(values):
                item = QTableWidgetItem(value)
                item.setTextAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
                self._work_order_table.setItem(row_index, col_index, item)

        if rows:
            self._work_order_table.selectRow(0)

        self._on_work_order_selection_changed()

    def selected_request_id(self) -> int | None:
        row = self._request_table.currentRow()
        if row < 0 or row >= len(self._request_ids):
            return None
        return self._request_ids[row]

    def selected_work_order_id(self) -> int | None:
        row = self._work_order_table.currentRow()
        if row < 0 or row >= len(self._work_order_ids):
            return None
        return self._work_order_ids[row]

    def _selected_request_row(self) -> MaintenanceRequestRow | None:
        request_id = self.selected_request_id()
        if request_id is None:
            return None
        return self._request_rows.get(request_id)

    def _selected_work_order_row(self) -> WorkOrderRow | None:
        work_order_id = self.selected_work_order_id()
        if work_order_id is None:
            return None
        return self._work_order_rows.get(work_order_id)

    def _on_request_selection_changed(self) -> None:
        row = self._selected_request_row()
        request_id = self.selected_request_id()

        if row is None:
            self._schedule_btn.setEnabled(False)
            self._resolve_btn.setEnabled(False)
            self._close_btn.setEnabled(False)
            self.request_selected.emit(None)
            return

        status = row.request_status.upper()
        self._schedule_btn.setEnabled(status in {"NEW", "SCHEDULED", "IN_PROGRESS"})
        self._resolve_btn.setEnabled(status in {"SCHEDULED", "IN_PROGRESS"})
        self._close_btn.setEnabled(status == "RESOLVED")
        self.request_selected.emit(request_id)

    def _on_work_order_selection_changed(self) -> None:
        row = self._selected_work_order_row()
        if row is None:
            self._start_work_btn.setEnabled(False)
            self._complete_work_btn.setEnabled(False)
            self._add_work_log_btn.setEnabled(False)
            return

        status = row.status.upper()
        self._start_work_btn.setEnabled(status in {"NEW", "ASSIGNED"})
        self._complete_work_btn.setEnabled(status in {"NEW", "ASSIGNED", "IN_PROGRESS"})
        self._add_work_log_btn.setEnabled(status in {"IN_PROGRESS", "DONE"})

    def _on_schedule_clicked(self) -> None:
        request_id = self.selected_request_id()
        if request_id is not None:
            self.schedule_requested.emit(request_id)

    def _on_resolve_clicked(self) -> None:
        request_id = self.selected_request_id()
        if request_id is not None:
            self.resolve_requested.emit(request_id)

    def _on_close_clicked(self) -> None:
        request_id = self.selected_request_id()
        if request_id is not None:
            self.close_requested.emit(request_id)

    def _on_start_work_clicked(self) -> None:
        work_order_id = self.selected_work_order_id()
        if work_order_id is not None:
            self.start_work_requested.emit(work_order_id)

    def _on_complete_work_clicked(self) -> None:
        work_order_id = self.selected_work_order_id()
        if work_order_id is not None:
            self.complete_work_requested.emit(work_order_id)

    def _on_add_work_log_clicked(self) -> None:
        work_order_id = self.selected_work_order_id()
        if work_order_id is not None:
            self.add_work_log_requested.emit(work_order_id)
