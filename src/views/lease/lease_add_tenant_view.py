from __future__ import annotations

from decimal import Decimal

from PySide6.QtWidgets import (
	QCheckBox,
	QComboBox,
	QDialog,
	QDialogButtonBox,
	QDoubleSpinBox,
	QFormLayout,
	QMessageBox,
	QVBoxLayout,
)


class LeaseAddTenantView(QDialog):
	def __init__(
		self,
		tenants: list[tuple[int, str]],
		parent=None,
	) -> None:
		super().__init__(parent)
		self.setWindowTitle("Add Tenant to Lease")
		self.setMinimumWidth(420)
		self._tenants = tenants
		self._build_ui()

	def _build_ui(self) -> None:
		layout = QVBoxLayout(self)
		form = QFormLayout()

		self._tenant_combo = QComboBox()
		for tenant_id, label in self._tenants:
			self._tenant_combo.addItem(label, tenant_id)
		form.addRow("Tenant *", self._tenant_combo)

		self._set_rent_share = QCheckBox("Set rent share")
		self._set_rent_share.toggled.connect(self._on_toggle_rent_share)
		form.addRow("", self._set_rent_share)

		self._rent_share = QDoubleSpinBox()
		self._rent_share.setRange(0, 999999.99)
		self._rent_share.setDecimals(2)
		self._rent_share.setPrefix("£ ")
		self._rent_share.setEnabled(False)
		form.addRow("Rent Share", self._rent_share)

		self._lead_tenant = QCheckBox("Mark as lead tenant / primary contact")
		form.addRow("", self._lead_tenant)

		layout.addLayout(form)

		buttons = QDialogButtonBox(
			QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
		)
		buttons.accepted.connect(self._on_accept)
		buttons.rejected.connect(self.reject)
		layout.addWidget(buttons)

	def _on_toggle_rent_share(self, checked: bool) -> None:
		self._rent_share.setEnabled(bool(checked))
		if not checked:
			self._rent_share.setValue(0.00)

	def _on_accept(self) -> None:
		if self._tenant_combo.count() == 0:
			QMessageBox.warning(self, "Validation", "No available tenant to add.")
			return
		self.accept()

	def get_data(self) -> tuple[int, Decimal | None, bool]:
		rent_share: Decimal | None = None
		if self._set_rent_share.isChecked():
			rent_share = Decimal(str(self._rent_share.value()))
		return (
			int(self._tenant_combo.currentData()),
			rent_share,
			self._lead_tenant.isChecked(),
		)
