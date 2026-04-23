from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
	QDialog,
	QDialogButtonBox,
	QFormLayout,
	QGroupBox,
	QLabel,
	QPushButton,
	QTableWidget,
	QTableWidgetItem,
	QVBoxLayout,
)

from src.services.lease_service import LeaseRow
from src.services.lease_service import LeaseTenantRow


class LeaseDetailView(QDialog):
	terminate_tenant_requested = Signal(int, int)  # lease_id, tenant_id

	def __init__(
		self,
		lease: LeaseRow,
		apartment_label: str,
		tenant_rows: list[LeaseTenantRow],
		tenant_labels: dict[int, str],
		parent=None,
	) -> None:
		super().__init__(parent)
		self.setWindowTitle(f"Lease Details - #{lease.id}")
		self.setMinimumWidth(650)
		self._build_ui(
			lease=lease,
			apartment_label=apartment_label,
			tenant_rows=tenant_rows,
			tenant_labels=tenant_labels,
		)

	def _build_ui(
		self,
		lease: LeaseRow,
		apartment_label: str,
		tenant_rows: list[LeaseTenantRow],
		tenant_labels: dict[int, str],
	) -> None:
		root = QVBoxLayout(self)

		lease_box = QGroupBox("Lease Summary")
		form = QFormLayout(lease_box)
		form.setSpacing(8)
		form.addRow(QLabel("<b>Lease ID</b>"), QLabel(str(lease.id)))
		form.addRow(QLabel("<b>Apartment</b>"), QLabel(apartment_label))
		form.addRow(QLabel("<b>Start Date</b>"), QLabel(str(lease.start_date)))
		form.addRow(QLabel("<b>End Date</b>"), QLabel(str(lease.end_date)))
		form.addRow(QLabel("<b>Monthly Rent</b>"), QLabel(f"£{lease.monthly_rent:,.2f}"))
		form.addRow(QLabel("<b>Deposit</b>"), QLabel(f"£{lease.deposit_amount:,.2f}"))
		form.addRow(QLabel("<b>Status</b>"), QLabel(lease.lease_status))
		root.addWidget(lease_box)

		tenant_box = QGroupBox("Tenants")
		tenant_layout = QVBoxLayout(tenant_box)
		is_joint_lease = len(tenant_rows) > 1
		can_terminate_individual_tenant = is_joint_lease and lease.lease_status in {"PENDING", "ACTIVE"}
		tenant_table = QTableWidget(0, 5)
		tenant_table.setHorizontalHeaderLabels(["Tenant ID", "Tenant", "Lead", "Rent Share", "Action"])
		tenant_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
		tenant_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
		tenant_table.horizontalHeader().setStretchLastSection(True)
		tenant_table.setRowCount(len(tenant_rows))
		for row_index, tenant_row in enumerate(tenant_rows):
			values = [
				str(tenant_row.tenant_id),
				tenant_labels.get(tenant_row.tenant_id, f"Tenant #{tenant_row.tenant_id}"),
				"Yes" if tenant_row.is_lead_tenant else "No",
				f"£{tenant_row.rent_share:,.2f}" if tenant_row.rent_share is not None else "—",
			]
			for col_index, value in enumerate(values):
				item = QTableWidgetItem(value)
				item.setTextAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
				tenant_table.setItem(row_index, col_index, item)
			if can_terminate_individual_tenant:
				terminate_btn = QPushButton("Terminate")
				terminate_btn.clicked.connect(
					lambda _, lease_id=lease.id, current_tenant_id=tenant_row.tenant_id: (
						self.terminate_tenant_requested.emit(lease_id, current_tenant_id)
					)
				)
				tenant_table.setCellWidget(row_index, 4, terminate_btn)
			else:
				action_item = QTableWidgetItem("—")
				action_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
				tenant_table.setItem(row_index, 4, action_item)
		tenant_layout.addWidget(tenant_table)
		if not is_joint_lease:
			tenant_layout.addWidget(QLabel("Individual terminate is available only for joint lease."))
		root.addWidget(tenant_box)

		buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
		buttons.rejected.connect(self.reject)
		root.addWidget(buttons)
