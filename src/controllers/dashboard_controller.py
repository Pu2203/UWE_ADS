# Author: Sadhman - 24060963
from src.controllers.report_controller import ReportController
import logging

logger = logging.getLogger(__name__)

class DashboardController:
    """
    Controller for the main manager dashboard overview.
    """
    def __init__(self):
        self.report_controller = ReportController()

    def get_dashboard_summary(self):
        """Pulls a quick summary of all reports for the dashboard."""
        try:
            occupancy = self.report_controller.fetch_occupancy_report()
            financial = self.report_controller.fetch_financial_report()
            maintenance = self.report_controller.fetch_maintenance_report()
            
            return {
                "occupancy_records": len(occupancy),
                "financial_records": len(financial),
                "maintenance_records": len(maintenance),
                "status": "Success"
            }
        except Exception as e:
            logger.error(f"Dashboard summary failed: {e}")
            return {"status": "Error", "message": str(e)}