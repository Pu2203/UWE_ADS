# Author: Sadhman - 24060963
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QPushButton, QTextEdit
from PySide6.QtCore import Qt
from src.controllers.dashboard_controller import DashboardController

class DashboardView(QWidget):
    """
    The main graphical dashboard for Managers and Admins.
    """
    def __init__(self):
        super().__init__()
        self.controller = DashboardController()
        self.setup_ui()

    def setup_ui(self):
        # Create the layout (how things are arranged on screen)
        self.layout = QVBoxLayout(self)
        
        # Add a title
        self.title_label = QLabel("📊 Manager Dashboard & Reports")
        self.title_label.setStyleSheet("font-size: 24px; font-weight: bold; margin-bottom: 10px;")
        self.title_label.setAlignment(Qt.AlignCenter)
        self.layout.addWidget(self.title_label)

        # Add a button to load the data
        self.btn_load_reports = QPushButton("🔄 Load System Reports")
        self.btn_load_reports.setStyleSheet("font-size: 16px; padding: 10px; background-color: #4CAF50; color: white;")
        self.btn_load_reports.clicked.connect(self.display_reports)
        self.layout.addWidget(self.btn_load_reports)

        # Add a text box to show the results
        self.results_box = QTextEdit()
        self.results_box.setReadOnly(True)
        self.results_box.setStyleSheet("font-size: 14px; background-color: #f4f4f4;")
        self.layout.addWidget(self.results_box)

    def display_reports(self):
        """Triggered when the button is clicked."""
        self.results_box.setText("Loading data from database...\n")
        
        summary = self.controller.get_dashboard_summary()
        
        if summary.get("status") == "Success":
            display_text = (
                f"✅ DATA LOADED SUCCESSFULLY\n\n"
                f"🏢 Occupancy Report: Found {summary['occupancy_records']} active office records.\n"
                f"💰 Financial Report: Found {summary['financial_records']} active financial records.\n"
                f"🔧 Maintenance Report: Found {summary['maintenance_records']} active maintenance records.\n\n"
                f"System is running normally."
            )
            self.results_box.setText(display_text)
        else:
            self.results_box.setText(f"❌ Error loading reports: {summary.get('message')}")