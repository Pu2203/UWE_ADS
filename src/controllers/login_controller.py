"""Author: Quang - 25037726"""

from __future__ import annotations

from PySide6.QtWidgets import QMessageBox

from src.core.exceptions import DuplicateError
from src.core.exceptions import NotFoundError
from src.core.exceptions import ValidationError
from src.core.session_state import SessionUser
from src.services.auth_service import AuthService
from src.services.auth_service import RegisterAccountData
from src.views.login_view import ForgotPasswordDialog
from src.views.login_view import LoginView
from src.views.login_view import RegisterAccountDialog


class LoginController:
    def __init__(self, auth_service: AuthService) -> None:
        self._auth_service = auth_service
        self._authenticated_user: SessionUser | None = None

    # Run the login dialog and return the authenticated user if successful
    def run_login(self, app_name: str) -> SessionUser | None:
        view = LoginView(app_name=app_name)
        view.login_submitted.connect(lambda username, password: self._handle_login(view, username, password))
        view.register_requested.connect(lambda: self._handle_register(view))
        view.forgot_password_requested.connect(lambda: self._handle_forgot_password(view))

        if view.exec() == LoginView.DialogCode.Accepted:
            return self._authenticated_user
        return None

    # Handle the login logic when the user submits the form
    def _handle_login(self, view: LoginView, username: str, password: str) -> None:
        view.clear_error()
        if not username or not password:
            view.set_error("Please enter both username and password.")
            return

        user = self._auth_service.login(username=username, password=password)
        if user is None:
            view.set_error("Invalid username or password.")
            return

        self._authenticated_user = user
        view.accept()

    def _handle_register(self, view: LoginView) -> None:
        try:
            office_options = self._auth_service.list_registration_offices()
        except Exception as exc:
            QMessageBox.critical(view, "Registration Error", str(exc))
            return

        if not office_options:
            QMessageBox.warning(view, "Registration", "No active office is available for registration.")
            return

        dialog = RegisterAccountDialog(
            office_options=[(item.id, item.label) for item in office_options],
            parent=view,
        )
        if dialog.exec() != RegisterAccountDialog.DialogCode.Accepted:
            return

        payload = dialog.get_data()
        try:
            registration = self._auth_service.register_account(
                RegisterAccountData(
                    password=str(payload["password"]),
                    first_name=str(payload["first_name"]),
                    last_name=str(payload["last_name"]),
                    dob=payload["dob"],
                    office_id=int(payload["office_id"]),
                    personal_email=payload["personal_email"],
                    ni_number=payload["ni_number"],
                    phone=payload["phone"],
                )
            )
            QMessageBox.information(
                view,
                "Registration Submitted",
                f"Your username is: {registration.username}\n\n"
                "Your account was created and is pending approval. "
                "An Admin or Manager must approve it and assign your role before you can use the system. "
                "Your business email will be created automatically when the role is assigned.",
            )
        except (DuplicateError, ValidationError, NotFoundError) as exc:
            QMessageBox.warning(view, "Registration Failed", str(exc))
        except Exception as exc:
            QMessageBox.critical(view, "Registration Error", str(exc))

    def _handle_forgot_password(self, view: LoginView) -> None:
        dialog = ForgotPasswordDialog(parent=view)
        if dialog.exec() != ForgotPasswordDialog.DialogCode.Accepted:
            return

        payload = dialog.get_data()
        try:
            self._auth_service.request_password_reset(
                username=payload["username"],
                email=payload["email"],
            )
            QMessageBox.information(
                view,
                "Request Submitted",
                "If your details match an eligible account, your password reset request has been recorded. "
                "Please contact an Admin or Manager for your temporary password.",
            )
        except ValidationError as exc:
            QMessageBox.warning(view, "Password Reset", str(exc))
        except Exception as exc:
            QMessageBox.critical(view, "Password Reset Error", str(exc))
        
    def _handle_logout(self) -> None:
        self._authenticated_user = None
