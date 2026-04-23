from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QHeaderView,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from src.services.report_service import OccupancyReportRow


class OccupancyReportView(QWidget):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._build_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        self._table = QTableWidget(0, 6)
        self._table.setHorizontalHeaderLabels(
            [
                "Office",
                "Total Apartments",
                "Occupied",
                "Available",
                "Maintenance",
                "Occupancy Rate",
            ]
        )
        self._table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        root.addWidget(self._table)

    def load_data(self, rows: list[OccupancyReportRow]) -> None:
        self._table.setRowCount(len(rows))
        for row_index, row in enumerate(rows):
            occupancy_rate = 0.0
            if row.total_apartments > 0:
                occupancy_rate = (row.occupied_apartments / row.total_apartments) * 100
            values = [
                row.office_name,
                str(row.total_apartments),
                str(row.occupied_apartments),
                str(row.available_apartments),
                str(row.maintenance_apartments),
                f"{occupancy_rate:.2f}%",
            ]
            for col_index, value in enumerate(values):
                item = QTableWidgetItem(value)
                item.setTextAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
                self._table.setItem(row_index, col_index, item)
