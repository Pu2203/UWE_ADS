from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
	QHBoxLayout,
	QLabel,
	QPushButton,
	QTableWidget,
	QTableWidgetItem,
	QVBoxLayout,
	QWidget,
)

from src.services.lease_service import LeaseRow


class LeaseListView(QWidget):
	create_requested = Signal()
	activate_requested = Signal(int)
	end_requested = Signal(int)

	def __init__(self, parent=None) -> None:
		super().__init__(parent)
		self._row_ids: list[int] = []
		self._build_ui()

	def _build_ui(self) -> None:
		layout = QVBoxLayout(self)
		layout.setContentsMargins(16, 16, 16, 16)
		layout.setSpacing(10)

		title = QLabel("Leases")
		title.setStyleSheet("font-size: 18px; font-weight: bold;")
		layout.addWidget(title)

		actions = QHBoxLayout()
		self._create_btn = QPushButton("+ Create Lease")
		self._create_btn.clicked.connect(self.create_requested)
		actions.addWidget(self._create_btn)

		self._activate_btn = QPushButton("Activate")
		self._activate_btn.setEnabled(False)
		self._activate_btn.clicked.connect(self._on_activate)
		actions.addWidget(self._activate_btn)

		self._end_btn = QPushButton("End")
		self._end_btn.setEnabled(False)
		self._end_btn.clicked.connect(self._on_end)
		actions.addWidget(self._end_btn)

		actions.addStretch(1)
		layout.addLayout(actions)

		self._table = QTableWidget(0, 7)
		self._table.setHorizontalHeaderLabels(
			["Lease ID", "Tenant", "Apartment", "Start", "End", "Rent", "Status"]
		)
		self._table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
		self._table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
		self._table.itemSelectionChanged.connect(self._on_selection_changed)
		layout.addWidget(self._table)

	def load_data(self, rows: list[LeaseRow]) -> None:
		self._row_ids = []
		self._table.setRowCount(len(rows))
		for index, row in enumerate(rows):
			self._row_ids.append(row.id)
			values = [
				str(row.id),
				str(row.tenant_id),
				str(row.apartment_id),
				str(row.start_date),
				str(row.end_date),
				f"£{row.monthly_rent:,.2f}",
				row.lease_status,
			]
			for column, value in enumerate(values):
				item = QTableWidgetItem(value)
				item.setTextAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
				self._table.setItem(index, column, item)
		self._on_selection_changed()

	def _selected_lease_id(self) -> int | None:
		row = self._table.currentRow()
		if row < 0 or row >= len(self._row_ids):
			return None
		return self._row_ids[row]

	def _on_selection_changed(self) -> None:
		selected = self._selected_lease_id() is not None
		self._activate_btn.setEnabled(selected)
		self._end_btn.setEnabled(selected)

	def _on_activate(self) -> None:
		lease_id = self._selected_lease_id()
		if lease_id is not None:
			self.activate_requested.emit(lease_id)

	def _on_end(self) -> None:
		lease_id = self._selected_lease_id()
		if lease_id is not None:
			self.end_requested.emit(lease_id)
