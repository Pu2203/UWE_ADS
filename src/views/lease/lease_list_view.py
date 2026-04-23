from __future__ import annotations

from PySide6.QtGui import QColor
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
	QComboBox,
	QHeaderView,
	QHBoxLayout,
	QLabel,
	QPushButton,
	QTableWidget,
	QTableWidgetItem,
	QVBoxLayout,
	QWidget,
)

from src.services.lease_service import LeaseRow

_STATUS_COLORS: dict[str, QColor] = {
	"PENDING": QColor("#fff3cd"),
	"ACTIVE": QColor("#d4edda"),
	"ENDED": QColor("#cce5ff"),
	"TERMINATED": QColor("#f8d7da"),
}


class LeaseListView(QWidget):
	create_requested = Signal()
	add_tenant_requested = Signal(int)
	detail_requested = Signal(int)
	activate_requested = Signal(int)
	end_requested = Signal(int)
	terminate_requested = Signal(int)
	refresh_requested = Signal()
	status_filter_changed = Signal(object)

	def __init__(self, parent=None) -> None:
		super().__init__(parent)
		self._row_ids: list[int] = []
		self._rows: list[LeaseRow] = []
		self._build_ui()

	def _build_ui(self) -> None:
		layout = QVBoxLayout(self)
		layout.setContentsMargins(16, 16, 16, 16)
		layout.setSpacing(10)

		title = QLabel("Leases")
		title.setStyleSheet("font-size: 18px; font-weight: bold;")
		layout.addWidget(title)

		filters = QHBoxLayout()
		self._status_filter = QComboBox()
		self._status_filter.addItem("All Statuses", userData=None)
		self._status_filter.addItem("Pending", userData="PENDING")
		self._status_filter.addItem("Active", userData="ACTIVE")
		self._status_filter.addItem("Ended", userData="ENDED")
		self._status_filter.addItem("Terminated", userData="TERMINATED")
		self._status_filter.currentIndexChanged.connect(self._on_filter_changed)
		filters.addWidget(QLabel("Status:"))
		filters.addWidget(self._status_filter)
		filters.addStretch(1)
		layout.addLayout(filters)

		actions = QHBoxLayout()
		self._create_btn = QPushButton("+ Create Lease")
		self._create_btn.clicked.connect(self.create_requested)
		actions.addWidget(self._create_btn)

		self._add_tenant_btn = QPushButton("Add Tenant")
		self._add_tenant_btn.setEnabled(False)
		self._add_tenant_btn.clicked.connect(self._on_add_tenant)
		actions.addWidget(self._add_tenant_btn)

		self._activate_btn = QPushButton("Activate")
		self._activate_btn.setEnabled(False)
		self._activate_btn.clicked.connect(self._on_activate)
		actions.addWidget(self._activate_btn)

		self._end_btn = QPushButton("End")
		self._end_btn.setEnabled(False)
		self._end_btn.clicked.connect(self._on_end)
		actions.addWidget(self._end_btn)

		self._terminate_btn = QPushButton("Terminate")
		self._terminate_btn.setEnabled(False)
		self._terminate_btn.clicked.connect(self._on_terminate)
		actions.addWidget(self._terminate_btn)

		self._refresh_btn = QPushButton("Refresh")
		self._refresh_btn.clicked.connect(self.refresh_requested)
		actions.addWidget(self._refresh_btn)

		actions.addStretch(1)
		self._count_label = QLabel("0 leases")
		actions.addWidget(self._count_label)
		layout.addLayout(actions)

		self._table = QTableWidget(0, 9)
		self._table.setHorizontalHeaderLabels(
			["Lease ID", "Lead Tenant", "Apartment", "Start", "End", "Rent", "Deposit", "Tenants", "Status"]
		)
		self._table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
		self._table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
		self._table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
		self._table.horizontalHeader().setStretchLastSection(True)
		self._table.itemSelectionChanged.connect(self._on_selection_changed)
		self._table.doubleClicked.connect(self._on_row_double_clicked)
		layout.addWidget(self._table)

	def load_data(
		self,
		rows: list[LeaseRow],
		tenant_labels: dict[int, str] | None = None,
		apartment_labels: dict[int, str] | None = None,
		tenant_counts: dict[int, int] | None = None,
		lead_tenant_ids: dict[int, int] | None = None,
	) -> None:
		self._row_ids = []
		self._rows = list(rows)
		tenant_labels = tenant_labels or {}
		apartment_labels = apartment_labels or {}
		tenant_counts = tenant_counts or {}
		lead_tenant_ids = lead_tenant_ids or {}
		self._table.setRowCount(len(rows))
		for index, row in enumerate(rows):
			self._row_ids.append(row.id)
			lead_tenant_id = int(lead_tenant_ids.get(row.id, row.tenant_id))
			values = [
				str(row.id),
				tenant_labels.get(lead_tenant_id, f"Tenant #{lead_tenant_id}"),
				apartment_labels.get(row.apartment_id, f"Apartment #{row.apartment_id}"),
				str(row.start_date),
				str(row.end_date),
				f"£{row.monthly_rent:,.2f}",
				f"£{row.deposit_amount:,.2f}",
				str(max(int(tenant_counts.get(row.id, 1)), 1)),
				row.lease_status,
			]
			for column, value in enumerate(values):
				item = QTableWidgetItem(value)
				item.setTextAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
				if column == len(values) - 1:
					bg = _STATUS_COLORS.get(row.lease_status)
					if bg is not None:
						item.setBackground(bg)
				self._table.setItem(index, column, item)
		self._count_label.setText(f"{len(rows)} lease{'s' if len(rows) != 1 else ''}")
		self._on_selection_changed()

	def _selected_lease_id(self) -> int | None:
		row = self._table.currentRow()
		if row < 0 or row >= len(self._row_ids):
			return None
		return self._row_ids[row]

	def _selected_lease(self) -> LeaseRow | None:
		row = self._table.currentRow()
		if row < 0 or row >= len(self._rows):
			return None
		return self._rows[row]

	def _on_selection_changed(self) -> None:
		selected_row = self._selected_lease()
		if selected_row is None:
			self._add_tenant_btn.setEnabled(False)
			self._activate_btn.setEnabled(False)
			self._end_btn.setEnabled(False)
			self._terminate_btn.setEnabled(False)
			return

		status = selected_row.lease_status
		self._add_tenant_btn.setEnabled(status in {"PENDING", "ACTIVE"})
		self._activate_btn.setEnabled(status == "PENDING")
		self._end_btn.setEnabled(status in {"PENDING", "ACTIVE"})
		self._terminate_btn.setEnabled(status in {"PENDING", "ACTIVE"})

	def _on_add_tenant(self) -> None:
		lease_id = self._selected_lease_id()
		if lease_id is not None:
			self.add_tenant_requested.emit(lease_id)

	def _on_activate(self) -> None:
		lease_id = self._selected_lease_id()
		if lease_id is not None:
			self.activate_requested.emit(lease_id)

	def _on_end(self) -> None:
		lease_id = self._selected_lease_id()
		if lease_id is not None:
			self.end_requested.emit(lease_id)

	def _on_terminate(self) -> None:
		lease_id = self._selected_lease_id()
		if lease_id is not None:
			self.terminate_requested.emit(lease_id)

	def _on_filter_changed(self) -> None:
		self.status_filter_changed.emit(self._status_filter.currentData())

	def _on_row_double_clicked(self) -> None:
		lease_id = self._selected_lease_id()
		if lease_id is not None:
			self.detail_requested.emit(lease_id)
