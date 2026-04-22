from __future__ import annotations

from datetime import datetime, timedelta

from PySide6.QtCore import QDateTime
from PySide6.QtWidgets import (
    QComboBox,
    QDateTimeEdit,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QMessageBox,
    QVBoxLayout,
)

from src.services.maintenance_service import ScheduleMaintenanceData


class MaintenanceScheduleView(QDialog):
    def __init__(self, request_id: int, staff: list[tuple[int, str]], parent=None) -> None:
        super().__init__(parent)
        self._request_id = request_id
        self._staff = staff
        self.setWindowTitle("Schedule Maintenance")
        self.setMinimumWidth(440)
        self._build_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        form = QFormLayout()
        form.setSpacing(10)

        self._staff_combo = QComboBox()
        for staff_id, label in self._staff:
            self._staff_combo.addItem(label, staff_id)
        form.addRow("Assign To *", self._staff_combo)

        now = datetime.now().replace(second=0, microsecond=0)
        start = now + timedelta(hours=1)
        end = start + timedelta(hours=2)

        self._start_edit = QDateTimeEdit()
        self._start_edit.setCalendarPopup(True)
        self._start_edit.setDateTime(QDateTime(start))
        form.addRow("Scheduled Start *", self._start_edit)

        self._end_edit = QDateTimeEdit()
        self._end_edit.setCalendarPopup(True)
        self._end_edit.setDateTime(QDateTime(end))
        form.addRow("Scheduled End *", self._end_edit)

        root.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._on_accept)
        buttons.rejected.connect(self.reject)
        root.addWidget(buttons)

    def _on_accept(self) -> None:
        if self._staff_combo.count() == 0:
            QMessageBox.warning(self, "Validation", "No maintenance staff available.")
            return

        start_dt = self._start_edit.dateTime().toPython()
        end_dt = self._end_edit.dateTime().toPython()

        if end_dt <= start_dt:
            QMessageBox.warning(self, "Validation", "End time must be after start time.")
            return

        if start_dt < datetime.now():
            QMessageBox.warning(self, "Validation", "Scheduled start time cannot be in the past.")
            return

        self.accept()

    def get_data(self) -> ScheduleMaintenanceData:
        return ScheduleMaintenanceData(
            request_id=self._request_id,
            assigned_to_employee_id=int(self._staff_combo.currentData()),
            scheduled_start=self._start_edit.dateTime().toPython(),
            scheduled_end=self._end_edit.dateTime().toPython(),
        )