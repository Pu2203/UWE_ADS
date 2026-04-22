from __future__ import annotations

from datetime import date
from decimal import Decimal

from PySide6.QtWidgets import (
	QCheckBox,
	QComboBox,
	QDateEdit,
	QDialog,
	QDialogButtonBox,
	QDoubleSpinBox,
	QFormLayout,
	QMessageBox,
	QSpinBox,
	QVBoxLayout,
)

from src.services.lease_service import LeaseData


class LeaseFormView(QDialog):
	def __init__(self, tenants: list[tuple[int, str]], apartments: list[tuple[int, str]], parent=None) -> None:
		super().__init__(parent)
		self.setWindowTitle("Create Lease")
		self.setMinimumWidth(420)
		self._tenants = tenants
		self._apartments = apartments
		self._build_ui()

	def _build_ui(self) -> None:
		layout = QVBoxLayout(self)
		form = QFormLayout()

		self._tenant_combo = QComboBox()
		for tenant_id, label in self._tenants:
			self._tenant_combo.addItem(label, tenant_id)
		form.addRow("Tenant *", self._tenant_combo)

		self._apartment_combo = QComboBox()
		for apartment_id, label in self._apartments:
			self._apartment_combo.addItem(label, apartment_id)
		form.addRow("Apartment *", self._apartment_combo)

		self._start_date = QDateEdit()
		self._start_date.setCalendarPopup(True)
		self._start_date.setDate(date.today())
		form.addRow("Start Date *", self._start_date)

		self._end_date = QDateEdit()
		self._end_date.setCalendarPopup(True)
		self._end_date.setDate(date.today().replace(year=date.today().year + 1))
		form.addRow("End Date *", self._end_date)

		self._rent = QDoubleSpinBox()
		self._rent.setRange(0.00, 999999.99)
		self._rent.setDecimals(2)
		self._rent.setPrefix("£ ")
		form.addRow("Monthly Rent *", self._rent)

		self._deposit = QDoubleSpinBox()
		self._deposit.setRange(0.00, 999999.99)
		self._deposit.setDecimals(2)
		self._deposit.setPrefix("£ ")
		form.addRow("Deposit", self._deposit)

		self._minimum_months = QSpinBox()
		self._minimum_months.setRange(0, 120)
		form.addRow("Minimum Tenancy Months", self._minimum_months)

		self._bills_included = QCheckBox("Bills Included")
		form.addRow("", self._bills_included)

		layout.addLayout(form)

		buttons = QDialogButtonBox(
			QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
		)
		buttons.accepted.connect(self._on_accept)
		buttons.rejected.connect(self.reject)
		layout.addWidget(buttons)

	def _on_accept(self) -> None:
		if self._tenant_combo.count() == 0:
			QMessageBox.warning(self, "Validation", "A tenant must be selected.")
			return

		if self._apartment_combo.count() == 0:
			QMessageBox.warning(self, "Validation", "An apartment must be selected.")
			return

		start_date = self._start_date.date().toPython()
		end_date = self._end_date.date().toPython()

		if end_date <= start_date:
			QMessageBox.warning(self, "Validation", "End date must be after start date.")
			return

		if self._rent.value() <= 0:
			QMessageBox.warning(self, "Validation", "Monthly rent must be greater than zero.")
			return

		if self._deposit.value() < 0:
			QMessageBox.warning(self, "Validation", "Deposit cannot be negative.")
			return

		self.accept()

	def get_data(self) -> LeaseData:
		return LeaseData(
			tenant_id=int(self._tenant_combo.currentData()),
			apartment_id=int(self._apartment_combo.currentData()),
			start_date=self._start_date.date().toPython(),
			end_date=self._end_date.date().toPython(),
			monthly_rent=Decimal(str(self._rent.value())),
			deposit_amount=Decimal(str(self._deposit.value())),
			minimum_tenancy_months=self._minimum_months.value(),
			bills_included=self._bills_included.isChecked(),
			lease_status="PENDING",
		)