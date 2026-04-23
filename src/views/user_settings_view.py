"""Author: Quang - 25037726"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from src.services.auth_service import UserSettingsProfile


class UserSettingsView(QWidget):
    refresh_requested = Signal()
    change_password_requested = Signal()

    def __init__(self, profile: UserSettingsProfile | None = None, parent=None) -> None:
        super().__init__(parent)
        self._profile = profile
        self._value_labels: dict[str, QLabel] = {}
        self._build_ui()
        if profile is not None:
            self.set_profile(profile)

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(10)

        header_row = QHBoxLayout()
        title = QLabel("User Settings")
        title.setStyleSheet("font-size: 18px; font-weight: 600;")
        header_row.addWidget(title)
        header_row.addStretch(1)

        refresh_btn = QPushButton("Refresh")
        refresh_btn.clicked.connect(self.refresh_requested)
        header_row.addWidget(refresh_btn)

        change_password_btn = QPushButton("Change Password")
        change_password_btn.clicked.connect(self.change_password_requested)
        header_row.addWidget(change_password_btn)
        layout.addLayout(header_row)

        form = QFormLayout()
        for key, label in [
            ("username", "Username"),
            ("first_name", "First Name"),
            ("last_name", "Last Name"),
            ("business_email", "Business Email"),
            ("personal_email", "Personal Email"),
            ("phone", "Phone"),
            ("roles", "Roles"),
            ("dob", "Date of Birth"),
            ("employment_status", "Employment Status"),
        ]:
            value_label = QLabel("-")
            self._value_labels[key] = value_label
            form.addRow(label, value_label)
        layout.addLayout(form)

    def set_profile(self, profile: UserSettingsProfile) -> None:
        self._profile = profile
        self._value_labels["username"].setText(self._value(profile.username))
        self._value_labels["first_name"].setText(self._value(profile.first_name))
        self._value_labels["last_name"].setText(self._value(profile.last_name))
        self._value_labels["business_email"].setText(self._value(profile.business_email))
        self._value_labels["personal_email"].setText(self._value(profile.personal_email))
        self._value_labels["phone"].setText(self._value(profile.phone))
        self._value_labels["roles"].setText(
            self._value(", ".join(profile.roles) if profile.roles else None)
        )
        self._value_labels["dob"].setText(self._value(str(profile.dob) if profile.dob else None))
        self._value_labels["employment_status"].setText(self._value(profile.employment_status))

    @staticmethod
    def _value(value: str | None) -> str:
        return value if value else "-"


class UserSettingsDialog(QDialog):
    def __init__(self, profile: UserSettingsProfile, parent=None) -> None:
        super().__init__(parent)
        self._profile = profile
        self.setWindowTitle("User Settings")
        self.setModal(True)
        self.setMinimumWidth(460)
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        title = QLabel("User Settings")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("font-size: 18px; font-weight: 600;")

        form = QFormLayout()
        form.addRow("Username", QLabel(self._value(self._profile.username)))
        form.addRow("First Name", QLabel(self._value(self._profile.first_name)))
        form.addRow("Last Name", QLabel(self._value(self._profile.last_name)))
        form.addRow("Business Email", QLabel(self._value(self._profile.business_email)))
        form.addRow("Personal Email", QLabel(self._value(self._profile.personal_email)))
        form.addRow("Phone", QLabel(self._value(self._profile.phone)))
        form.addRow("Roles", QLabel(self._value(", ".join(self._profile.roles) if self._profile.roles else None)))
        form.addRow("Date of Birth", QLabel(self._value(str(self._profile.dob) if self._profile.dob else None)))
        form.addRow("Employment Status", QLabel(self._value(self._profile.employment_status)))

        layout.addWidget(title)
        layout.addLayout(form)

    @staticmethod
    def _value(value: str | None) -> str:
        return value if value else "-"


class ChangePasswordDialog(QDialog):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Change Password")
        self.setModal(True)
        self.setMinimumWidth(420)
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        form = QFormLayout()

        self._current_password_input = QLineEdit()
        self._current_password_input.setEchoMode(QLineEdit.EchoMode.Password)
        form.addRow("Current Password", self._current_password_input)

        self._new_password_input = QLineEdit()
        self._new_password_input.setEchoMode(QLineEdit.EchoMode.Password)
        form.addRow("New Password", self._new_password_input)

        self._confirm_password_input = QLineEdit()
        self._confirm_password_input.setEchoMode(QLineEdit.EchoMode.Password)
        form.addRow("Confirm New Password", self._confirm_password_input)

        layout.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._on_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _on_accept(self) -> None:
        current_password = self._current_password_input.text()
        new_password = self._new_password_input.text()
        confirm_password = self._confirm_password_input.text()

        if not current_password:
            QMessageBox.warning(self, "Validation", "Current password is required.")
            return
        if not new_password:
            QMessageBox.warning(self, "Validation", "New password is required.")
            return
        if len(new_password) < 8:
            QMessageBox.warning(self, "Validation", "New password must be at least 8 characters.")
            return
        if new_password != confirm_password:
            QMessageBox.warning(self, "Validation", "New password and confirmation do not match.")
            return

        self.accept()

    def get_data(self) -> tuple[str, str]:
        return self._current_password_input.text(), self._new_password_input.text()
