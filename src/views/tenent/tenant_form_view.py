from __future__ import annotations

from datetime import date

from PySide6.QtCore import QDate
from PySide6.QtWidgets import (
    QComboBox,
    QDateEdit,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QVBoxLayout,
)

from src.services.tenant_service import TenantData

_STATUS_OPTIONS: list[tuple[str, str]] = [
    ("Active", "ACTIVE"),
    ("Inactive", "INACTIVE"),
    ("Blacklisted", "BLACKLISTED"),
]

_MIN_DOB = QDate(1900, 1, 1)


class TenantFormView(QDialog):
    def __init__(
        self,
        tenant: TenantData | None = None,
        allow_status_edit: bool = False,
        allow_blacklist_status: bool = False,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._tenant = tenant
        self._allow_status_edit = allow_status_edit
        self._allow_blacklist_status = allow_blacklist_status
        self.setWindowTitle("Edit Tenant" if tenant else "Add Tenant")
        self.setMinimumWidth(420)
        self._build_ui()
        if tenant is not None:
            self._populate(tenant)

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        form = QFormLayout()
        form.setSpacing(10)

        self._first_name_input = QLineEdit()
        form.addRow("First Name *", self._first_name_input)

        self._last_name_input = QLineEdit()
        form.addRow("Last Name *", self._last_name_input)

        self._email_input = QLineEdit()
        self._email_input.setPlaceholderText("name@example.com")
        form.addRow("Email *", self._email_input)

        self._phone_input = QLineEdit()
        self._phone_input.setPlaceholderText("07123 456789")
        form.addRow("Phone *", self._phone_input)

        self._ni_number_input = QLineEdit()
        if self._tenant is None:
            self._ni_number_input.setPlaceholderText("AB123456C")
        else:
            self._ni_number_input.setPlaceholderText("Leave blank to keep current NI")
        form.addRow("NI Number", self._ni_number_input)

        self._dob_input = QDateEdit()
        self._dob_input.setCalendarPopup(True)
        self._dob_input.setMinimumDate(_MIN_DOB)
        self._dob_input.setSpecialValueText("Not set")
        self._dob_input.setDate(_MIN_DOB)
        form.addRow("Date of Birth", self._dob_input)

        self._occupation_input = QLineEdit()
        form.addRow("Occupation", self._occupation_input)

        self._status_combo = QComboBox()
        for label, value in _STATUS_OPTIONS:
            if value == "BLACKLISTED" and not self._allow_blacklist_status:
                continue
            self._status_combo.addItem(label, userData=value)
        self._status_combo.setEnabled(self._allow_status_edit)
        form.addRow("Status", self._status_combo)

        hint = QLabel(
            "NI number is required for new tenants. When editing, leave NI blank to keep the stored value."
        )
        hint.setWordWrap(True)
        layout.addWidget(hint)
        layout.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._on_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _populate(self, tenant: TenantData) -> None:
        self._first_name_input.setText(tenant.first_name)
        self._last_name_input.setText(tenant.last_name)
        self._email_input.setText(tenant.email)
        self._phone_input.setText(tenant.phone)
        self._occupation_input.setText(tenant.occupation or "")

        if tenant.dob is not None:
            self._dob_input.setDate(QDate(tenant.dob.year, tenant.dob.month, tenant.dob.day))
        else:
            self._dob_input.setDate(_MIN_DOB)

        for index in range(self._status_combo.count()):
            if self._status_combo.itemData(index) == tenant.status:
                self._status_combo.setCurrentIndex(index)
                break

    def _on_accept(self) -> None:
        if not self._first_name_input.text().strip():
            QMessageBox.warning(self, "Validation", "First name is required.")
            return
        if not self._last_name_input.text().strip():
            QMessageBox.warning(self, "Validation", "Last name is required.")
            return
        if not self._email_input.text().strip():
            QMessageBox.warning(self, "Validation", "Email is required.")
            return
        if not self._phone_input.text().strip():
            QMessageBox.warning(self, "Validation", "Phone is required.")
            return
        if self._tenant is None and not self._ni_number_input.text().strip():
            QMessageBox.warning(self, "Validation", "NI number is required for new tenants.")
            return
        self.accept()

    def get_data(self) -> TenantData:
        selected_dob = self._dob_input.date()
        dob_value: date | None = None
        if selected_dob > _MIN_DOB:
            dob_value = selected_dob.toPython()

        status = self._status_combo.currentData() or "ACTIVE"
        if self._tenant is not None and not self._allow_status_edit:
            status = self._tenant.status

        return TenantData(
            tenant_id=self._tenant.tenant_id if self._tenant is not None else None,
            first_name=self._first_name_input.text().strip(),
            last_name=self._last_name_input.text().strip(),
            email=self._email_input.text().strip(),
            phone=self._phone_input.text().strip(),
            ni_number=self._ni_number_input.text().strip() or None,
            dob=dob_value,
            occupation=self._occupation_input.text().strip() or None,
            status=status,
        )
