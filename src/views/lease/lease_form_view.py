from __future__ import annotations

from datetime import date
from decimal import Decimal

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
	QAbstractSpinBox,
	QCheckBox,
	QComboBox,
	QCompleter,
	QDateEdit,
	QDialog,
	QDialogButtonBox,
	QDoubleSpinBox,
	QFormLayout,
	QMessageBox,
	QVBoxLayout,
)

from src.services.lease_service import LeaseData


class LeaseFormView(QDialog):
	def __init__(
		self,
		tenants: list[tuple[int, str]],
		apartments: list[tuple[int, str, Decimal]],
		parent=None,
	) -> None:
		super().__init__(parent)
		self.setWindowTitle("Create Lease")
		self.setMinimumWidth(420)
		self._tenants = tenants
		self._apartments = apartments
		self._apartment_rent_by_id: dict[int, Decimal] = {}
		self._build_ui()

	def _build_ui(self) -> None:
		layout = QVBoxLayout(self)
		form = QFormLayout()

		self._tenant_combo = QComboBox()
		for tenant_id, label in self._tenants:
			self._tenant_combo.addItem(label, tenant_id)
		self._tenant_combo.setEditable(True)
		self._tenant_combo.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
		self._tenant_combo.setMaxVisibleItems(20)
		tenant_completer = QCompleter(self._tenant_combo.model(), self._tenant_combo)
		tenant_completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
		tenant_completer.setFilterMode(Qt.MatchFlag.MatchContains)
		tenant_completer.setCompletionMode(QCompleter.CompletionMode.PopupCompletion)
		self._tenant_combo.setCompleter(tenant_completer)
		if self._tenant_combo.lineEdit() is not None:
			self._tenant_combo.lineEdit().setPlaceholderText("Search tenant by name or ID")
		form.addRow("Tenant *", self._tenant_combo)

		self._apartment_combo = QComboBox()
		for apartment_id, label, monthly_rent in self._apartments:
			self._apartment_combo.addItem(label, apartment_id)
			self._apartment_rent_by_id[int(apartment_id)] = Decimal(str(monthly_rent))
		self._apartment_combo.currentIndexChanged.connect(self._sync_rent_from_apartment)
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
		self._rent.setRange(0, 999999.99)
		self._rent.setDecimals(2)
		self._rent.setPrefix("£ ")
		self._rent.setReadOnly(True)
		self._rent.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons)
		form.addRow("Monthly Rent *", self._rent)

		self._deposit = QDoubleSpinBox()
		self._deposit.setRange(0, 999999.99)
		self._deposit.setDecimals(2)
		self._deposit.setPrefix("£ ")
		form.addRow("Deposit", self._deposit)

		self._bills_included = QCheckBox("Bills Included")
		form.addRow("", self._bills_included)

		layout.addLayout(form)

		buttons = QDialogButtonBox(
			QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
		)
		buttons.accepted.connect(self._on_accept)
		buttons.rejected.connect(self.reject)
		layout.addWidget(buttons)
		self._sync_rent_from_apartment()

	def _on_accept(self) -> None:
		if self._tenant_combo.count() == 0 or self._apartment_combo.count() == 0:
			QMessageBox.warning(self, "Validation", "Tenant and apartment are required.")
			return
		if self._tenant_combo.currentIndex() < 0 or self._tenant_combo.currentData() is None:
			QMessageBox.warning(self, "Validation", "Please select a valid tenant from the list.")
			return
		apartment_id = self._apartment_combo.currentData()
		if apartment_id is None or int(apartment_id) not in self._apartment_rent_by_id:
			QMessageBox.warning(self, "Validation", "Selected apartment does not have a monthly rent.")
			return
		self.accept()

	def _sync_rent_from_apartment(self) -> None:
		apartment_id = self._apartment_combo.currentData()
		if apartment_id is None:
			self._rent.setValue(0.0)
			return
		rent = self._apartment_rent_by_id.get(int(apartment_id))
		self._rent.setValue(float(rent) if rent is not None else 0.0)

	def get_data(self) -> LeaseData:
		selected_apartment_id = int(self._apartment_combo.currentData())
		monthly_rent = self._apartment_rent_by_id.get(selected_apartment_id, Decimal("0.00"))
		return LeaseData(
			tenant_id=int(self._tenant_combo.currentData()),
			apartment_id=selected_apartment_id,
			start_date=self._start_date.date().toPython(),
			end_date=self._end_date.date().toPython(),
			monthly_rent=monthly_rent,
			deposit_amount=Decimal(str(self._deposit.value())),
			bills_included=self._bills_included.isChecked(),
			lease_status="PENDING",
		)
