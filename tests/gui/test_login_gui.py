"""Author: Quang - 25037726"""

from __future__ import annotations

from types import SimpleNamespace

import pytest

pytest.importorskip("PySide6")

from PySide6.QtCore import QDate
from PySide6.QtWidgets import QCheckBox
from PySide6.QtWidgets import QPushButton

import src.controllers.login_controller as login_controller_module
from src.controllers.login_controller import LoginController
from src.views.login_view import ForgotPasswordDialog
from src.views.login_view import LoginView
from src.views.login_view import RegisterAccountDialog


class _FakeAuthService:
    def __init__(self) -> None:
        self.request_payload = None
        self.register_payload = None

    def list_registration_offices(self):
        return [SimpleNamespace(id=7, label="Head Office (Bristol)")]

    def register_account(self, data) -> object:
        self.register_payload = data
        return SimpleNamespace(account_id=101, username="hq1-phung")

    def request_password_reset(self, username: str, email: str) -> None:
        self.request_payload = {"username": username, "email": email}


def test_login_view_has_forgot_password_button(qapp):
    _ = qapp
    view = LoginView(app_name="PAMS")

    buttons = view.findChildren(QPushButton)
    labels = {button.text() for button in buttons}

    assert "Forgot Password" in labels


def test_forgot_password_dialog_collects_username_and_email(qapp):
    _ = qapp
    dialog = ForgotPasswordDialog()

    dialog._username_input.setText("alice")
    dialog._email_input.setText("alice@example.com")

    assert dialog.get_data() == {"username": "alice", "email": "alice@example.com"}


def test_register_account_dialog_collects_ni_number(qapp):
    _ = qapp
    dialog = RegisterAccountDialog(office_options=[(7, "Head Office (Bristol)")])

    dialog._password_input.setText("Password123")
    dialog._confirm_password_input.setText("Password123")
    dialog._first_name_input.setText("Alice")
    dialog._last_name_input.setText("Stone")
    dialog._dob_input.setDate(QDate(2000, 1, 1))
    dialog._email_input.setText("alice@example.com")
    dialog._ni_number_input.setText("AB123456C")
    dialog._confirmation_checkbox.setChecked(True)

    payload = dialog.get_data()

    assert payload["ni_number"] == "AB123456C"
    assert "username" not in payload


def test_register_account_dialog_has_confirmation_checkbox(qapp):
    _ = qapp
    dialog = RegisterAccountDialog(office_options=[(7, "Head Office (Bristol)")])

    checkbox = dialog.findChild(QCheckBox)

    assert checkbox is not None
    assert "I hereby confirm the above information is correct" in checkbox.text()


def test_login_controller_shows_generic_password_reset_message(monkeypatch, qapp):
    _ = qapp
    auth_service = _FakeAuthService()
    controller = LoginController(auth_service=auth_service)
    view = LoginView(app_name="PAMS")

    class _AcceptedDialog:
        DialogCode = ForgotPasswordDialog.DialogCode

        def __init__(self, parent=None):
            self.parent = parent

        def exec(self):
            return ForgotPasswordDialog.DialogCode.Accepted

        def get_data(self):
            return {"username": "alice", "email": "alice@example.com"}

    info_calls = []
    monkeypatch.setattr(login_controller_module, "ForgotPasswordDialog", _AcceptedDialog)
    monkeypatch.setattr(
        login_controller_module.QMessageBox,
        "information",
        lambda *args: info_calls.append(args),
    )

    controller._handle_forgot_password(view)

    assert auth_service.request_payload == {"username": "alice", "email": "alice@example.com"}
    assert info_calls
    assert "If your details match an eligible account" in info_calls[0][2]


def test_login_controller_shows_generated_username_after_registration(monkeypatch, qapp):
    _ = qapp
    auth_service = _FakeAuthService()
    controller = LoginController(auth_service=auth_service)
    view = LoginView(app_name="PAMS")

    class _AcceptedDialog:
        DialogCode = RegisterAccountDialog.DialogCode

        def __init__(self, office_options, parent=None):
            self.office_options = office_options
            self.parent = parent

        def exec(self):
            return RegisterAccountDialog.DialogCode.Accepted

        def get_data(self):
            return {
                "password": "Password123",
                "first_name": "Huy Quang",
                "last_name": "Phung",
                "dob": QDate(2000, 1, 1).toPython(),
                "office_id": 7,
                "personal_email": "hq@example.com",
                "ni_number": "AB123456C",
                "phone": "07123456789",
            }

    info_calls = []
    monkeypatch.setattr(login_controller_module, "RegisterAccountDialog", _AcceptedDialog)
    monkeypatch.setattr(
        login_controller_module.QMessageBox,
        "information",
        lambda *args: info_calls.append(args),
    )

    controller._handle_register(view)

    assert auth_service.register_payload is not None
    assert info_calls
    assert "Your username is: hq1-phung" in info_calls[0][2]
