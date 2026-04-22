# Author: Sadhman - 24060963
from src.services.report_service import ReportService
import logging

logger = logging.getLogger(__name__)

class ReportController:
    """
    Controller handling report generation requests from the UI.
    """
    def __init__(self):
        self.report_service = ReportService()

    def fetch_occupancy_report(self):
        logger.info("Fetching occupancy report data for UI")
        return self.report_service.generate_occupancy_report()

    def fetch_financial_report(self):
        logger.info("Fetching financial report data for UI")
        return self.report_service.generate_financial_report()

    def fetch_maintenance_report(self):
        logger.info("Fetching maintenance report data for UI")
        return self.report_service.generate_maintenance_report()