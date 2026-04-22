# Author: Sadhman - 24060963
import pytest
from unittest.mock import MagicMock
from src.services.report_service import ReportService

@pytest.fixture
def report_service():
    service = ReportService()
    service.report_repo = MagicMock()
    return service

def test_generate_occupancy_report(report_service):
    report_service.report_repo.get_occupancy_report.return_value = [{"total_apartments": 50}]
    result = report_service.generate_occupancy_report()
    assert result[0]["total_apartments"] == 50

def test_generate_financial_report(report_service):
    report_service.report_repo.get_financial_report.return_value = [{"total_invoiced": 15000.00}]
    result = report_service.generate_financial_report()
    assert result[0]["total_invoiced"] == 15000.00