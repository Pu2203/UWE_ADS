from __future__ import annotations

from decimal import Decimal

import src.services.report_service as report_service_module
from src.repositories.report_repository import FinanceReportRecord
from src.repositories.report_repository import MaintenanceReportRecord
from src.repositories.report_repository import OccupancyReportRecord
from src.services.report_service import ReportService


class _FakeSession:
    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


class _FakeReportRepo:
    def __init__(self) -> None:
        self.office_ids_seen: list[int | None] = []

    def list_occupancy(self, office_id: int | None = None) -> list[OccupancyReportRecord]:
        self.office_ids_seen.append(office_id)
        return [
            OccupancyReportRecord(
                office_id=1,
                office_name="Bristol Office",
                total_apartments=10,
                occupied_apartments=7,
                available_apartments=2,
                maintenance_apartments=1,
            )
        ]

    def list_finance(self, office_id: int | None = None) -> list[FinanceReportRecord]:
        self.office_ids_seen.append(office_id)
        return [
            FinanceReportRecord(
                office_id=1,
                office_name="Bristol Office",
                total_invoices=20,
                total_invoiced=Decimal("25000.00"),
                invoiced_paid_or_partial=Decimal("23000.00"),
                total_payments_received=Decimal("22000.00"),
                outstanding_amount=Decimal("3000.00"),
            )
        ]

    def list_maintenance(self, office_id: int | None = None) -> list[MaintenanceReportRecord]:
        self.office_ids_seen.append(office_id)
        return [
            MaintenanceReportRecord(
                office_id=1,
                office_name="Bristol Office",
                total_requests=12,
                resolved_requests=10,
                total_maintenance_cost=Decimal("1800.50"),
                total_time_taken_hours=Decimal("48.25"),
            )
        ]


def _wire(monkeypatch, fake_repo: _FakeReportRepo) -> None:
    monkeypatch.setattr(report_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(report_service_module, "ReportRepository", lambda _s: fake_repo)


def test_location_scoped_role_uses_office_id(monkeypatch):
    service = ReportService()
    fake_repo = _FakeReportRepo()
    _wire(monkeypatch, fake_repo)

    rows = service.list_occupancy_report(user_role="finance", user_office_id=7)

    assert len(rows) == 1
    assert fake_repo.office_ids_seen[-1] == 7


def test_non_location_scoped_role_reads_all_offices(monkeypatch):
    service = ReportService()
    fake_repo = _FakeReportRepo()
    _wire(monkeypatch, fake_repo)

    rows = service.list_finance_report(user_role="manager", user_office_id=7)

    assert len(rows) == 1
    assert fake_repo.office_ids_seen[-1] is None


def test_dashboard_snapshot_aggregates_values(monkeypatch):
    service = ReportService()
    fake_repo = _FakeReportRepo()
    _wire(monkeypatch, fake_repo)

    snapshot = service.get_dashboard_snapshot(user_role="admin", user_office_id=None)

    assert snapshot.total_apartments == 10
    assert snapshot.occupied_apartments == 7
    assert snapshot.occupancy_rate == Decimal("70.00")
    assert snapshot.outstanding_amount == Decimal("3000.00")
    assert snapshot.total_maintenance_cost == Decimal("1800.50")
    assert snapshot.total_requests == 12
