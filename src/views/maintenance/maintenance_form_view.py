from __future__ import annotations

from datetime import date

from PySide6.QtCore import QDate
from PySide6.QtWidgets import (
    QComboBox,
    QDateEdit,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QMessageBox,
    QTextEdit,
    QVBoxLayout,
)

from src.services.maintenance_service import MaintenanceRequestData


class MaintenanceFormView(QDialog):
    def __init__(
        self,
        apartments: list[tuple[int, str]],
        tenants: list[tuple[int, str]],
        reporters: list[tuple[int, str]],
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._apartments = apartments
        self._tenants = tenants
        self._reporters = reporters
        self.setWindowTitle("Report Maintenance Request")
        self.setMinimumWidth(480)
        self._build_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        form = QFormLayout()
        form.setSpacing(10)

        self._apartment_combo = QComboBox()
        for apartment_id, label in self._apartments:
            self._apartment_combo.addItem(label, apartment_id)
        form.addRow("Apartment *", self._apartment_combo)

        self._tenant_combo = QComboBox()
        self._tenant_combo.addItem("None", None)
        for tenant_id, label in self._tenants:
            self._tenant_combo.addItem(label, tenant_id)
        form.addRow("Tenant", self._tenant_combo)

        self._reported_by_combo = QComboBox()
        self._reported_by_combo.addItem("None", None)
        for employee_id, label in self._reporters:
            self._reported_by_combo.addItem(label, employee_id)
        form.addRow("Reported By Employee", self._reported_by_combo)

        self._priority_combo = QComboBox()
        for value in ["LOW", "MEDIUM", "HIGH", "CRITICAL"]:
            self._priority_combo.addItem(value.title(), value)
        self._priority_combo.setCurrentIndex(1)
        form.addRow("Priority *", self._priority_combo)

        self._date_reported_edit = QDateEdit()
        self._date_reported_edit.setCalendarPopup(True)
        self._date_reported_edit.setDate(QDate.currentDate())
        form.addRow("Date Reported *", self._date_reported_edit)

        self._description_input = QTextEdit()
        self._description_input.setPlaceholderText("Describe the maintenance issue...")
        self._description_input.setMinimumHeight(120)
        form.addRow("Description *", self._description_input)

        root.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._on_accept)
        buttons.rejected.connect(self.reject)
        root.addWidget(buttons)

    def _on_accept(self) -> None:
        if self._apartment_combo.count() == 0:
            QMessageBox.warning(self, "Validation", "No apartments available.")
            return

        description = self._description_input.toPlainText().strip()
        if not description:
            QMessageBox.warning(self, "Validation", "Description is required.")
            return

        if len(description) < 5:
            QMessageBox.warning(
                self,
                "Validation",
                "Description should be at least 5 characters long.",
            )
            return

        self.accept()

    def get_data(self) -> MaintenanceRequestData:
        reported_qdate = self._date_reported_edit.date()
        reported_date = date(
            reported_qdate.year(),
            reported_qdate.month(),
            reported_qdate.day(),
        )
        return MaintenanceRequestData(
            apartment_id=int(self._apartment_combo.currentData()),
            tenant_id=self._tenant_combo.currentData(),
            reported_by_employee_id=self._reported_by_combo.currentData(),
            description=self._description_input.toPlainText().strip(),
            priority=str(self._priority_combo.currentData()),
            date_reported=reported_date,
        )
