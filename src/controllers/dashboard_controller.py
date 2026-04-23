from __future__ import annotations

from PySide6.QtWidgets import QMessageBox

from src.core.session_state import SessionUser
from src.services.report_service import ReportService
from src.views.dashboard_view import DashboardView


class DashboardController:
    def __init__(self, user: SessionUser) -> None:
        self._user = user
        self._service = ReportService()
        self._view = DashboardView()
        self._connect_signals()
        self._refresh()

    def get_view(self) -> DashboardView:
        return self._view

    def _connect_signals(self) -> None:
        self._view.refresh_requested.connect(self._refresh)

    def _refresh(self) -> None:
        try:
            snapshot = self._service.get_dashboard_snapshot(
                user_role=self._user.role,
                user_office_id=self._user.office_id,
            )
            self._view.load_snapshot(snapshot)
        except Exception as exc:
            QMessageBox.warning(self._view, "Dashboard", f"Unable to load dashboard data.\n{exc}")
