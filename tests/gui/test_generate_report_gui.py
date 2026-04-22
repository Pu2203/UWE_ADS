# Author: Sadhman - 24060963
import pytest
from PySide6.QtCore import Qt
from src.views.dashboard_view import DashboardView

@pytest.fixture
def dashboard_app(qapp):
    widget = DashboardView()
    widget.controller.get_dashboard_summary = lambda: {
        "status": "Success", "occupancy_records": 10, "financial_records": 20, "maintenance_records": 5
    }
    return widget

def test_dashboard_ui_loads(dashboard_app):
    assert dashboard_app.title_label.text() == "📊 Manager Dashboard & Reports"

def test_dashboard_button_click(dashboard_app, qtbot):
    qtbot.mouseClick(dashboard_app.btn_load_reports, Qt.LeftButton)
    assert "DATA LOADED SUCCESSFULLY" in dashboard_app.results_box.toPlainText()