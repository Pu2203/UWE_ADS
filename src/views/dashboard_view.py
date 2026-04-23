from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from src.services.report_service import DashboardSnapshot


class DashboardView(QWidget):
    refresh_requested = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._build_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(10)

        header = QHBoxLayout()
        title = QLabel("Dashboard")
        title.setStyleSheet("font-size: 18px; font-weight: bold;")
        header.addWidget(title)
        header.addStretch(1)
        refresh_btn = QPushButton("Refresh")
        refresh_btn.clicked.connect(self.refresh_requested)
        header.addWidget(refresh_btn)
        root.addLayout(header)

        cards = QGridLayout()
        cards.setHorizontalSpacing(12)
        cards.setVerticalSpacing(12)

        self._total_apartments_value = self._make_card(cards, 0, 0, "Total Apartments")
        self._occupied_apartments_value = self._make_card(cards, 0, 1, "Occupied Apartments")
        self._occupancy_rate_value = self._make_card(cards, 0, 2, "Occupancy Rate")
        self._outstanding_value = self._make_card(cards, 1, 0, "Outstanding Amount")
        self._maintenance_cost_value = self._make_card(cards, 1, 1, "Maintenance Cost")
        self._maintenance_requests_value = self._make_card(cards, 1, 2, "Maintenance Requests")
        root.addLayout(cards)
        root.addStretch(1)

    def _make_card(self, layout: QGridLayout, row: int, col: int, title: str) -> QLabel:
        box = QGroupBox(title)
        inner = QVBoxLayout(box)
        value_label = QLabel("—")
        value_label.setStyleSheet("font-size: 20px; font-weight: 600;")
        inner.addWidget(value_label)
        layout.addWidget(box, row, col)
        return value_label

    def load_snapshot(self, snapshot: DashboardSnapshot) -> None:
        self._total_apartments_value.setText(str(snapshot.total_apartments))
        self._occupied_apartments_value.setText(str(snapshot.occupied_apartments))
        self._occupancy_rate_value.setText(f"{snapshot.occupancy_rate:,.2f}%")
        self._outstanding_value.setText(f"£{snapshot.outstanding_amount:,.2f}")
        self._maintenance_cost_value.setText(f"£{snapshot.total_maintenance_cost:,.2f}")
        self._maintenance_requests_value.setText(str(snapshot.total_requests))
