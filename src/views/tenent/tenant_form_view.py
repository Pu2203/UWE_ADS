"""Tenant add/edit form dialog.
Author: <YOUR NAME> - <YOUR STUDENT ID>
"""
from __future__ import annotations

from PySide6.QtWidgets import (
    QDateEdit,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLineEdit,
    QMessageBox,
    QVBoxLayout,
)
from PySide6.QtCore import QDate

from src.services.tenant_service import TenantRow


class TenantFormView(QDialog):
    def __init__(self, tenant: TenantRow | None = None, parent=None) -> None:
        super().__init__(parent)
        self._tenant = tenant
        self._is_edit = tenant is not None
        self.setWindowTitle("Edit Tenant" if self._is_edit else "Add Tenant")
        self.setMinimumWidth(420)
        self._build_ui()
        if tenant:
            self._populate(tenant)

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        form = QFormLayout()
        form.setSpacing(10)

        self._first_name_input = QLineEdit()
        self._first_name_input.setPlaceholderText("e.g. Alice")
        form.addRow("First Name *", self._first_name_input)

        self._last_name_input = QLineEdit()
        self._last_name_input.setPlaceholderText("e.g. Smith")
        form.addRow("Last Name *", self._last_name_input)

        self._email_input = QLineEdit()
        self._email_input.setPlaceholderText("e.g. alice@example.com")
        form.addRow("Email *", self._email_input)

        self._phone_input = QLineEdit()
        self._phone_input.setPlaceholderText("e.g. 07123456789")
        form.addRow("Phone *", self._phone_input)

        self._ni_input = QLineEdit()
        self._ni_input.setPlaceholderText("e.g. AB123456C")
        if self._is_edit:
            self._ni_input.setEnabled(False)
            self._ni_input.setToolTip("NI number cannot be changed after registration")
        form.addRow("NI Number *", self._ni_input)

        self._dob_input = QDateEdit()
        self._dob_input.setCalendarPopup(True)
        self._dob_input.setDisplayFormat("yyyy-MM-dd")
        self._dob_input.setDate(QDate(2000, 1, 1))
        form.addRow("Date of Birth", self._dob_input)

        self._occupation_input = QLineEdit()
        self._occupation_input.setPlaceholderText("e.g. Engineer")
        form.addRow("Occupation", self._occupation_input)

        layout.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._on_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _populate(self, tenant: TenantRow) -> None:
        self._first_name_input.setText(tenant.first_name)
        self._first_name_input.setEnabled(False)
        self._last_name_input.setText(tenant.last_name)
        self._last_name_input.setEnabled(False)
        self._email_input.setText(tenant.email)
        self._phone_input.setText(tenant.phone or "")
        self._ni_input.setText("••••••••••")
        if tenant.dob:
            self._dob_input.setDate(QDate(tenant.dob.year, tenant.dob.month, tenant.dob.day))
        self._occupation_input.setText(tenant.occupation or "")

    def _on_accept(self) -> None:
        if not self._first_name_input.text().strip():
            QMessageBox.warning(self, "Validation", "First Name is required.")
            return
        if not self._last_name_input.text().strip():
            QMessageBox.warning(self, "Validation", "Last Name is required.")
            return
        if not self._email_input.text().strip():
            QMessageBox.warning(self, "Validation", "Email is required.")
            return
        if not self._phone_input.text().strip():
            QMessageBox.warning(self, "Validation", "Phone is required.")
            return
        if not self._is_edit and not self._ni_input.text().strip():
            QMessageBox.warning(self, "Validation", "NI Number is required.")
            return
        self.accept()

    def get_data(self) -> dict:
        data = {
            "first_name": self._first_name_input.text().strip(),
            "last_name": self._last_name_input.text().strip(),
            "email": self._email_input.text().strip(),
            "phone": self._phone_input.text().strip(),
            "dob": self._dob_input.date().toString("yyyy-MM-dd"),
            "occupation": self._occupation_input.text().strip() or None,
        }
        if not self._is_edit:
            data["ni_number"] = self._ni_input.text().strip()
        return data