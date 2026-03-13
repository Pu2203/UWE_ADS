from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


class LoginView(QDialog):
    # Signal emitted when the user submits the login form, with username and password as parameters
    login_submitted = Signal(str, str)


    def __init__(self, app_name: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"{app_name} - Login")
        self.setModal(True) # Make the dialog modal to block interaction with other windows until it's closed
        self.setFixedSize(420, 230)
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
        self._cancel_button = QPushButton("Cancel")
        
        button_row.addStretch()
        button_row.addWidget(self._login_button)
        button_row.addWidget(self._cancel_button)

        layout.addWidget(title)
        layout.addLayout(form)
        layout.addWidget(self._error_label)
        layout.addLayout(button_row)

        self._login_button.clicked.connect(self._on_login_clicked)
        self._cancel_button.clicked.connect(self.reject)
        self._password_input.returnPressed.connect(self._on_login_clicked)

    def _on_login_clicked(self) -> None:
        self.login_submitted.emit(self.get_username(), self.get_password())

    def get_username(self) -> str:
        return self._username_input.text().strip()

    def get_password(self) -> str:
        return self._password_input.text()

    def set_error(self, message: str) -> None:
        self._error_label.setText(message)

    def clear_error(self) -> None:
        self._error_label.setText("")
