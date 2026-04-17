from __future__ import annotations

from src.core.session_state import SessionUser
from src.services.auth_service import AuthService
from src.views.login_view import LoginView


class LoginController:
    def __init__(self, auth_service: AuthService) -> None:
        self._auth_service = auth_service
        self._authenticated_user: SessionUser | None = None

    # Run the login dialog and return the authenticated user if successful
    def run_login(self, app_name: str) -> SessionUser | None:
        view = LoginView(app_name=app_name)
        view.login_submitted.connect(lambda username, password: self._handle_login(view, username, password))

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
        
    def _handle_logout(self) -> None:
        self._authenticated_user = None
