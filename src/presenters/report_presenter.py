# Author: Sadhman - 24060963
from src.controllers.report_controller import ReportController

class ReportPresenter:
    """
    Formats report data before sending it to the Views.
    """
    def __init__(self):
        self.controller = ReportController()

    def get_formatted_occupancy(self):
        data = self.controller.fetch_occupancy_report()
        return f"Occupancy Data: {len(data)} records found."

    def get_formatted_finance(self):
        data = self.controller.fetch_financial_report()
        return f"Financial Data: {len(data)} records found."

    def get_formatted_maintenance(self):
        data = self.controller.fetch_maintenance_report()
        return f"Maintenance Data: {len(data)} records found."