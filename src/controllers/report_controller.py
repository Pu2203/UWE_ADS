from __future__ import annotations

from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from src.core.session_state import SessionUser
from src.services.report_service import ReportService
from src.views.reports.finance_report_view import FinanceReportView
from src.views.reports.maintenance_cost_report_view import MaintenanceCostReportView
from src.views.reports.occupancy_report_view import OccupancyReportView


class _ReportContainerView(QWidget):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._build_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(10)

        header = QHBoxLayout()
        title = QLabel("Reports")
        title.setStyleSheet("font-size: 18px; font-weight: bold;")
        header.addWidget(title)
        header.addStretch(1)
        self.refresh_btn = QPushButton("Refresh")
        header.addWidget(self.refresh_btn)
        root.addLayout(header)

        self.tabs = QTabWidget()
        self.occupancy_view = OccupancyReportView()
        self.finance_view = FinanceReportView()
        self.maintenance_view = MaintenanceCostReportView()
        self.tabs.addTab(self.occupancy_view, "Occupancy")
        self.tabs.addTab(self.finance_view, "Finance")
        self.tabs.addTab(self.maintenance_view, "Maintenance")
        root.addWidget(self.tabs)


class ReportController:
    def __init__(self, user: SessionUser) -> None:
        self._user = user
        self._service = ReportService()
        self._view = _ReportContainerView()
        self._view.refresh_btn.clicked.connect(self._refresh)
        self._refresh()

    def get_view(self) -> QWidget:
        return self._view

    def _refresh(self) -> None:
        try:
            occupancy_rows = self._service.list_occupancy_report(
                user_role=self._user.role,
                user_office_id=self._user.office_id,
            )
            finance_rows = self._service.list_finance_report(
                user_role=self._user.role,
                user_office_id=self._user.office_id,
            )
            maintenance_rows = self._service.list_maintenance_cost_report(
                user_role=self._user.role,
                user_office_id=self._user.office_id,
            )
            self._view.occupancy_view.load_data(occupancy_rows)
            self._view.finance_view.load_data(finance_rows)
            self._view.maintenance_view.load_data(maintenance_rows)
        except Exception as exc:
            QMessageBox.warning(self._view, "Reports", f"Unable to load reports.\n{exc}")
