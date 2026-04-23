from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy import text
from sqlalchemy.orm import Session


@dataclass(frozen=True)
class OccupancyReportRecord:
    office_id: int
    office_name: str
    total_apartments: int
    occupied_apartments: int
    available_apartments: int
    maintenance_apartments: int


@dataclass(frozen=True)
class FinanceReportRecord:
    office_id: int
    office_name: str
    total_invoices: int
    total_invoiced: Decimal
    invoiced_paid_or_partial: Decimal
    total_payments_received: Decimal
    outstanding_amount: Decimal


@dataclass(frozen=True)
class MaintenanceReportRecord:
    office_id: int
    office_name: str
    total_requests: int
    resolved_requests: int
    total_maintenance_cost: Decimal
    total_time_taken_hours: Decimal


class ReportRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def list_occupancy(self, office_id: int | None = None) -> list[OccupancyReportRecord]:
        query = (
            "SELECT office_id, office_name, total_apartments, occupied_apartments, "
            "available_apartments, maintenance_apartments "
            "FROM vw_apartment_occupancy "
            "WHERE (:office_id IS NULL OR office_id = :office_id) "
            "ORDER BY office_name"
        )
        rows = self._session.execute(text(query), {"office_id": office_id}).all()
        return [
            OccupancyReportRecord(
                office_id=int(row.office_id),
                office_name=str(row.office_name),
                total_apartments=int(row.total_apartments or 0),
                occupied_apartments=int(row.occupied_apartments or 0),
                available_apartments=int(row.available_apartments or 0),
                maintenance_apartments=int(row.maintenance_apartments or 0),
            )
            for row in rows
        ]

    def list_finance(self, office_id: int | None = None) -> list[FinanceReportRecord]:
        query = (
            "SELECT office_id, office_name, total_invoices, total_invoiced, "
            "invoiced_paid_or_partial, total_payments_received, outstanding_amount "
            "FROM vw_financial_report "
            "WHERE (:office_id IS NULL OR office_id = :office_id) "
            "ORDER BY office_name"
        )
        rows = self._session.execute(text(query), {"office_id": office_id}).all()
        return [
            FinanceReportRecord(
                office_id=int(row.office_id),
                office_name=str(row.office_name),
                total_invoices=int(row.total_invoices or 0),
                total_invoiced=Decimal(str(row.total_invoiced or 0)),
                invoiced_paid_or_partial=Decimal(str(row.invoiced_paid_or_partial or 0)),
                total_payments_received=Decimal(str(row.total_payments_received or 0)),
                outstanding_amount=Decimal(str(row.outstanding_amount or 0)),
            )
            for row in rows
        ]

    def list_maintenance(self, office_id: int | None = None) -> list[MaintenanceReportRecord]:
        query = (
            "SELECT office_id, office_name, total_requests, resolved_requests, "
            "total_maintenance_cost, total_time_taken_hours "
            "FROM vw_maintenance_report "
            "WHERE (:office_id IS NULL OR office_id = :office_id) "
            "ORDER BY office_name"
        )
        rows = self._session.execute(text(query), {"office_id": office_id}).all()
        return [
            MaintenanceReportRecord(
                office_id=int(row.office_id),
                office_name=str(row.office_name),
                total_requests=int(row.total_requests or 0),
                resolved_requests=int(row.resolved_requests or 0),
                total_maintenance_cost=Decimal(str(row.total_maintenance_cost or 0)),
                total_time_taken_hours=Decimal(str(row.total_time_taken_hours or 0)),
            )
            for row in rows
        ]
