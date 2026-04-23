from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from src.database.session_manager import get_session
from src.repositories.report_repository import FinanceReportRecord
from src.repositories.report_repository import MaintenanceReportRecord
from src.repositories.report_repository import OccupancyReportRecord
from src.repositories.report_repository import ReportRepository

_LOCATION_SCOPED_ROLES = {"front-desk", "maintenance", "finance"}


@dataclass(frozen=True)
class OccupancyReportRow:
    office_name: str
    total_apartments: int
    occupied_apartments: int
    available_apartments: int
    maintenance_apartments: int


@dataclass(frozen=True)
class FinanceReportRow:
    office_name: str
    total_invoices: int
    total_invoiced: Decimal
    paid_or_partial: Decimal
    total_payments_received: Decimal
    outstanding_amount: Decimal


@dataclass(frozen=True)
class MaintenanceCostReportRow:
    office_name: str
    total_requests: int
    resolved_requests: int
    total_maintenance_cost: Decimal
    total_time_taken_hours: Decimal


@dataclass(frozen=True)
class DashboardSnapshot:
    total_apartments: int
    occupied_apartments: int
    occupancy_rate: Decimal
    outstanding_amount: Decimal
    total_maintenance_cost: Decimal
    total_requests: int


class ReportService:
    def list_occupancy_report(
        self,
        *,
        user_role: str,
        user_office_id: int | None,
    ) -> list[OccupancyReportRow]:
        records = self._list_occupancy_records(user_role=user_role, user_office_id=user_office_id)
        return [self._to_occupancy_row(item) for item in records]

    def list_finance_report(
        self,
        *,
        user_role: str,
        user_office_id: int | None,
    ) -> list[FinanceReportRow]:
        records = self._list_finance_records(user_role=user_role, user_office_id=user_office_id)
        return [self._to_finance_row(item) for item in records]

    def list_maintenance_cost_report(
        self,
        *,
        user_role: str,
        user_office_id: int | None,
    ) -> list[MaintenanceCostReportRow]:
        records = self._list_maintenance_records(user_role=user_role, user_office_id=user_office_id)
        return [self._to_maintenance_row(item) for item in records]

    def get_dashboard_snapshot(
        self,
        *,
        user_role: str,
        user_office_id: int | None,
    ) -> DashboardSnapshot:
        occupancy_rows = self._list_occupancy_records(user_role=user_role, user_office_id=user_office_id)
        finance_rows = self._list_finance_records(user_role=user_role, user_office_id=user_office_id)
        maintenance_rows = self._list_maintenance_records(user_role=user_role, user_office_id=user_office_id)

        total_apartments = sum(item.total_apartments for item in occupancy_rows)
        occupied_apartments = sum(item.occupied_apartments for item in occupancy_rows)
        occupancy_rate = Decimal("0.00")
        if total_apartments > 0:
            occupancy_rate = (Decimal(occupied_apartments) / Decimal(total_apartments)) * Decimal("100")

        outstanding_amount = sum((item.outstanding_amount for item in finance_rows), Decimal("0"))
        total_maintenance_cost = sum((item.total_maintenance_cost for item in maintenance_rows), Decimal("0"))
        total_requests = sum(item.total_requests for item in maintenance_rows)

        return DashboardSnapshot(
            total_apartments=total_apartments,
            occupied_apartments=occupied_apartments,
            occupancy_rate=occupancy_rate.quantize(Decimal("0.01")),
            outstanding_amount=outstanding_amount.quantize(Decimal("0.01")),
            total_maintenance_cost=total_maintenance_cost.quantize(Decimal("0.01")),
            total_requests=total_requests,
        )

    def _list_occupancy_records(self, *, user_role: str, user_office_id: int | None) -> list[OccupancyReportRecord]:
        office_id = self._resolve_scope_office_id(user_role=user_role, user_office_id=user_office_id)
        with get_session() as session:
            repo = ReportRepository(session)
            return repo.list_occupancy(office_id=office_id)

    def _list_finance_records(self, *, user_role: str, user_office_id: int | None) -> list[FinanceReportRecord]:
        office_id = self._resolve_scope_office_id(user_role=user_role, user_office_id=user_office_id)
        with get_session() as session:
            repo = ReportRepository(session)
            return repo.list_finance(office_id=office_id)

    def _list_maintenance_records(
        self,
        *,
        user_role: str,
        user_office_id: int | None,
    ) -> list[MaintenanceReportRecord]:
        office_id = self._resolve_scope_office_id(user_role=user_role, user_office_id=user_office_id)
        with get_session() as session:
            repo = ReportRepository(session)
            return repo.list_maintenance(office_id=office_id)

    @staticmethod
    def _resolve_scope_office_id(*, user_role: str, user_office_id: int | None) -> int | None:
        if user_role in _LOCATION_SCOPED_ROLES:
            return user_office_id
        return None

    @staticmethod
    def _to_occupancy_row(record: OccupancyReportRecord) -> OccupancyReportRow:
        return OccupancyReportRow(
            office_name=record.office_name,
            total_apartments=record.total_apartments,
            occupied_apartments=record.occupied_apartments,
            available_apartments=record.available_apartments,
            maintenance_apartments=record.maintenance_apartments,
        )

    @staticmethod
    def _to_finance_row(record: FinanceReportRecord) -> FinanceReportRow:
        return FinanceReportRow(
            office_name=record.office_name,
            total_invoices=record.total_invoices,
            total_invoiced=record.total_invoiced,
            paid_or_partial=record.invoiced_paid_or_partial,
            total_payments_received=record.total_payments_received,
            outstanding_amount=record.outstanding_amount,
        )

    @staticmethod
    def _to_maintenance_row(record: MaintenanceReportRecord) -> MaintenanceCostReportRow:
        return MaintenanceCostReportRow(
            office_name=record.office_name,
            total_requests=record.total_requests,
            resolved_requests=record.resolved_requests,
            total_maintenance_cost=record.total_maintenance_cost,
            total_time_taken_hours=record.total_time_taken_hours,
        )
