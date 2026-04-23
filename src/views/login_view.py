from __future__ import annotations

from datetime import date

from PySide6.QtCore import Qt, Signal
from PySide6.QtCore import QDate
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDateEdit,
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


class LoginView(QDialog):
    # Signal emitted when the user submits the login form, with username and password as parameters
    login_submitted = Signal(str, str)
    register_requested = Signal()
    forgot_password_requested = Signal()


    def __init__(self, app_name: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"{app_name} - Login")
        self.setModal(True) # Make the dialog modal to block interaction with other windows until it's closed
        self.setFixedSize(520, 260)
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        title = QLabel("Sign In")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter) # Center the title text

        self._error_label = QLabel("")
        self._error_label.setStyleSheet("color: #b00020;")
        self._error_label.setWordWrap(True)

        # Create form layout for username and password inputs
        form = QFormLayout()
        
        self._username_input = QLineEdit()
        self._username_input.setPlaceholderText("Username")
        
        self._password_input = QLineEdit()
        self._password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self._password_input.setPlaceholderText("Password")
        
        form.addRow("Username", self._username_input)
        form.addRow("Password", self._password_input)

        # Create horizontal layout for the buttons
        button_row = QHBoxLayout()
        
        self._login_button = QPushButton("Login")
        self._forgot_password_button = QPushButton("Forgot Password")
        self._register_button = QPushButton("Create Account")
        self._cancel_button = QPushButton("Cancel")
        
        button_row.addStretch()
        button_row.addWidget(self._login_button)
        button_row.addWidget(self._forgot_password_button)
        button_row.addWidget(self._register_button)
        button_row.addWidget(self._cancel_button)

        layout.addWidget(title)
        layout.addLayout(form)
        layout.addWidget(self._error_label)
        layout.addLayout(button_row)

        self._login_button.clicked.connect(self._on_login_clicked)
        self._forgot_password_button.clicked.connect(self.forgot_password_requested.emit)
        self._register_button.clicked.connect(self.register_requested.emit)
        self._cancel_button.clicked.connect(self.reject)
        self._password_input.returnPressed.connect(self._on_login_clicked)

    def _on_login_clicked(self) -> None:
        self.login_submitted.emit(self._username_input.text().strip(), self._password_input.text())

    def set_error(self, message: str) -> None:
        self._error_label.setText(message)

    def clear_error(self) -> None:
        self._error_label.setText("")


class RegisterAccountDialog(QDialog):
    def __init__(self, office_options: list[tuple[int, str]], parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._office_options = office_options
        self.setWindowTitle("Create Account")
        self.setModal(True)
        self.setMinimumWidth(460)
        self._build_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        form = QFormLayout()
        form.setSpacing(10)
        
        self._email_input = QLineEdit()
        self._email_input.setPlaceholderText("Required")
        form.addRow("Personal Email *", self._email_input)

        self._password_input = QLineEdit()
        self._password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self._password_input.setPlaceholderText("At least 8 characters")
        form.addRow("Password *", self._password_input)

        self._confirm_password_input = QLineEdit()
        self._confirm_password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self._confirm_password_input.setPlaceholderText("Re-enter password")
        form.addRow("Confirm Password *", self._confirm_password_input)

        self._first_name_input = QLineEdit()
        form.addRow("First Name *", self._first_name_input)

        self._last_name_input = QLineEdit()
        form.addRow("Last Name *", self._last_name_input)

        self._dob_input = QDateEdit()
        self._dob_input.setCalendarPopup(True)
        self._dob_input.setDate(QDate.currentDate().addYears(-18))
        form.addRow("Date of Birth *", self._dob_input)

        self._office_combo = QComboBox()
        for office_id, label in self._office_options:
            self._office_combo.addItem(label, office_id)
        form.addRow("Office *", self._office_combo)

        self._ni_number_input = QLineEdit()
        self._ni_number_input.setPlaceholderText("Example: AB123456C")
        form.addRow("NI Number *", self._ni_number_input)

        self._phone_input = QLineEdit()
        self._phone_input.setPlaceholderText("Optional")
        form.addRow("Phone", self._phone_input)

        root.addLayout(form)

        self._confirmation_checkbox = QCheckBox(
            "I hereby confirm the above information is correct."
        )
        root.addWidget(self._confirmation_checkbox)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._on_accept)
        buttons.rejected.connect(self.reject)
        root.addWidget(buttons)

    def _on_accept(self) -> None:
        if not self._email_input.text().strip():
            QMessageBox.warning(self, "Validation", "Personal email is required.")
            return
        if not self._password_input.text():
            QMessageBox.warning(self, "Validation", "Password is required.")
            return
        if self._password_input.text() != self._confirm_password_input.text():
            QMessageBox.warning(self, "Validation", "Password and confirm password must match.")
            return
        if not self._first_name_input.text().strip():
            QMessageBox.warning(self, "Validation", "First name is required.")
            return
        if not self._last_name_input.text().strip():
            QMessageBox.warning(self, "Validation", "Last name is required.")
            return
        if self._office_combo.count() == 0:
            QMessageBox.warning(self, "Validation", "No offices are available for registration.")
            return
        if not self._ni_number_input.text().strip():
            QMessageBox.warning(self, "Validation", "NI number is required.")
            return
        if not self._confirmation_checkbox.isChecked():
            QMessageBox.warning(
                self,
                "Validation",
                "You must confirm the information is correct before submitting.",
            )
            return
        self.accept()

    def get_data(self) -> dict[str, object]:
        dob = self._dob_input.date()
        return {
            "personal_email": self._email_input.text().strip() or None,
            "password": self._password_input.text(),
            "first_name": self._first_name_input.text().strip(),
            "last_name": self._last_name_input.text().strip(),
            "dob": date(dob.year(), dob.month(), dob.day()),
            "office_id": int(self._office_combo.currentData()),
            "ni_number": self._ni_number_input.text().strip() or None,
            "phone": self._phone_input.text().strip() or None,
        }


class ForgotPasswordDialog(QDialog):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Request Password Reset")
        self.setModal(True)
        self.setMinimumWidth(420)
        self._build_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)

        instruction = QLabel(
            "Enter your username and work email address. "
            "If your details match an active employee account, an Admin or Manager can issue a temporary password."
        )
        instruction.setWordWrap(True)
        root.addWidget(instruction)

        form = QFormLayout()
        form.setSpacing(10)

        self._username_input = QLineEdit()
        self._username_input.setPlaceholderText("Username")
        form.addRow("Username *", self._username_input)

        self._email_input = QLineEdit()
        self._email_input.setPlaceholderText("Work email")
        form.addRow("Email *", self._email_input)

        root.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._on_accept)
        buttons.rejected.connect(self.reject)
        root.addWidget(buttons)

    def _on_accept(self) -> None:
        if not self._username_input.text().strip():
            QMessageBox.warning(self, "Validation", "Username is required.")
            self._username_input.setFocus()
            return
        if not self._email_input.text().strip():
            QMessageBox.warning(self, "Validation", "Email is required.")
            self._email_input.setFocus()
            return
        self.accept()

    def get_data(self) -> dict[str, str]:
        return {
            "username": self._username_input.text().strip(),
            "email": self._email_input.text().strip(),
        }
