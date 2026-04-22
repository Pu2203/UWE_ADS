# Author: Sadman - 24060963
from src.repositories.report_repository import ReportRepository
import logging

logger = logging.getLogger(__name__)

class ReportService:
    """
    Business logic for system reports.
    """
    
    def __init__(self):
        self.report_repo = ReportRepository()

    def generate_occupancy_report(self):
        logger.info("Generating Occupancy Report")
        return self.report_repo.get_occupancy_report()

    def generate_financial_report(self):
        logger.info("Generating Financial Report")
        return self.report_repo.get_financial_report()

    def generate_maintenance_report(self):
        logger.info("Generating Maintenance Report")
        return self.report_repo.get_maintenance_report()