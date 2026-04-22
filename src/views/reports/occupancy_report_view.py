# Author: Sadhman - 24060963
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel
from src.presenters.report_presenter import ReportPresenter

class OccupancyReportView(QWidget):
    """View dedicated to showing the Occupancy Report details."""
    def __init__(self):
        super().__init__()
        self.presenter = ReportPresenter()
        layout = QVBoxLayout(self)
        
        title = QLabel("🏢 Occupancy Details")
        title.setStyleSheet("font-size: 18px; font-weight: bold;")
        
        data_label = QLabel(self.presenter.get_formatted_occupancy())
        
        layout.addWidget(title)
        layout.addWidget(data_label)