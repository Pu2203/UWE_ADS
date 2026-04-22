# Author: Suyog Thapa - 24004906

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime

from sqlalchemy import text
from sqlalchemy.orm import Session


@dataclass
class MaintenanceRequestRecord:
    id: int
    apartment_id: int
    apartment_label: str
    tenant_id: int | None
    reported_by_employee_id: int | None
    description: str
    priority: str
    request_status: str
    date_reported: date
    scheduled_date: date | None
    resolved_date: date | None
    resolved_cost: float | None
    time_taken_hours: float | None
    reporter_label: str | None = None


@dataclass
class WorkOrderRecord:
    id: int
    maintenance_request_id: int
    assigned_to_employee_id: int
    scheduled_start: datetime | None
    scheduled_end: datetime | None
    status: str


@dataclass
class OptionRecord:
    id: int
    label: str


class MaintenanceRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def _table_exists(self, table_name: str) -> bool:
        row = self._session.execute(
            text(
                "SELECT COUNT(*) AS total "
                "FROM information_schema.tables "
                "WHERE table_schema = DATABASE() AND table_name = :table_name"
            ),
            {"table_name": table_name},
        ).first()
        if row is None:
            return False
        return bool(int(row.total or 0))

    def apartment_exists(self, apartment_id: int, office_id: int | None = None) -> bool:
        query = (
            "SELECT 1 "
            "FROM apartment ap "
            "JOIN building b ON b.id = ap.building_id "
            "WHERE ap.id = :id "
        )
        params: dict[str, object] = {"id": apartment_id}
        if office_id is not None:
            query += "AND b.office_id = :office_id "
            params["office_id"] = office_id
        query += "LIMIT 1"
        row = self._session.execute(text(query), params).first()
        return row is not None

    def tenant_exists(self, tenant_id: int) -> bool:
        row = self._session.execute(
            text("SELECT 1 FROM tenant WHERE id = :id LIMIT 1"),
            {"id": tenant_id},
        ).first()
        return row is not None

    def employee_exists(self, employee_id: int, office_id: int | None = None) -> bool:
        query = "SELECT 1 FROM employee WHERE id = :id "
        params: dict[str, object] = {"id": employee_id}
        if office_id is not None:
            query += "AND office_id = :office_id "
            params["office_id"] = office_id
        query += "LIMIT 1"
        row = self._session.execute(text(query), params).first()
        return row is not None

    def get_employee_id_by_account(
        self,
        account_id: int,
        office_id: int | None = None,
    ) -> int | None:
        query = (
            "SELECT e.id AS employee_id "
            "FROM employee_account ea "
            "JOIN employee e ON e.id = ea.employee_id "
            "WHERE ea.account_id = :account_id "
        )
        params: dict[str, object] = {"account_id": account_id}
        if office_id is not None:
            query += "AND e.office_id = :office_id "
            params["office_id"] = office_id
        query += "LIMIT 1"
        row = self._session.execute(text(query), params).first()
        if row is None:
            return None
        return int(row.employee_id)

    def create_request(
        self,
        apartment_id: int,
        description: str,
        priority: str,
        date_reported: date,
        tenant_id: int | None = None,
        reported_by_employee_id: int | None = None,
    ) -> int:
        self._session.execute(
            text(
                "INSERT INTO maintenance_request "
                "(apartment_id, tenant_id, reported_by_employee_id, description, priority, request_status, date_reported) "
                "VALUES (:apartment_id, :tenant_id, :reported_by_employee_id, :description, :priority, 'NEW', :date_reported)"
            ),
            {
                "apartment_id": apartment_id,
                "tenant_id": tenant_id,
                "reported_by_employee_id": reported_by_employee_id,
                "description": description,
                "priority": priority,
                "date_reported": date_reported,
            },
        )
        return int(self._session.execute(text("SELECT LAST_INSERT_ID() AS id")).scalar_one())

    def get_request_by_id(
        self,
        request_id: int,
        office_id: int | None = None,
    ) -> MaintenanceRequestRecord | None:
        query = (
            "SELECT mr.id, mr.apartment_id, mr.tenant_id, mr.reported_by_employee_id, "
            "mr.description, mr.priority, mr.request_status, mr.date_reported, mr.scheduled_date, "
            "mr.resolved_date, mr.resolved_cost, mr.time_taken_hours, "
            "CASE "
            "WHEN rep.id IS NULL THEN NULL "
            "ELSE CONCAT(rep.first_name, ' ', rep.last_name, ' (#', rep.id, ')') "
            "END AS reporter_label, "
            "CONCAT(ap.apartment_number, ' - ', b.building_name, ' (#', ap.id, ')') AS apartment_label "
            "FROM maintenance_request mr "
            "LEFT JOIN employee rep ON rep.id = mr.reported_by_employee_id "
            "JOIN apartment ap ON ap.id = mr.apartment_id "
            "JOIN building b ON b.id = ap.building_id "
            "WHERE mr.id = :id "
        )
        params: dict[str, object] = {"id": request_id}
        if office_id is not None:
            query += "AND b.office_id = :office_id "
            params["office_id"] = office_id
        row = self._session.execute(text(query), params).first()
        if row is None:
            return None
        return MaintenanceRequestRecord(
            id=int(row.id),
            apartment_id=int(row.apartment_id),
            apartment_label=str(row.apartment_label),
            tenant_id=int(row.tenant_id) if row.tenant_id is not None else None,
            reported_by_employee_id=(
                int(row.reported_by_employee_id) if row.reported_by_employee_id is not None else None
            ),
            description=str(row.description),
            priority=str(row.priority),
            request_status=str(row.request_status),
            date_reported=row.date_reported,
            scheduled_date=row.scheduled_date,
            resolved_date=row.resolved_date,
            resolved_cost=float(row.resolved_cost) if row.resolved_cost is not None else None,
            time_taken_hours=float(row.time_taken_hours) if row.time_taken_hours is not None else None,
            reporter_label=str(row.reporter_label).strip() if row.reporter_label is not None else None,
        )

    def list_requests(
        self,
        request_status: str | None = None,
        priority: str | None = None,
        apartment_id: int | None = None,
        office_id: int | None = None,
    ) -> list[MaintenanceRequestRecord]:
        query = (
            "SELECT mr.id, mr.apartment_id, mr.tenant_id, mr.reported_by_employee_id, "
            "mr.description, mr.priority, mr.request_status, mr.date_reported, mr.scheduled_date, "
            "mr.resolved_date, mr.resolved_cost, mr.time_taken_hours, "
            "CASE "
            "WHEN rep.id IS NULL THEN NULL "
            "ELSE CONCAT(rep.first_name, ' ', rep.last_name, ' (#', rep.id, ')') "
            "END AS reporter_label, "
            "CONCAT(ap.apartment_number, ' - ', b.building_name, ' (#', ap.id, ')') AS apartment_label "
            "FROM maintenance_request mr "
            "LEFT JOIN employee rep ON rep.id = mr.reported_by_employee_id "
            "JOIN apartment ap ON ap.id = mr.apartment_id "
            "JOIN building b ON b.id = ap.building_id "
            "WHERE 1=1 "
        )
        params: dict[str, object] = {}
        if request_status:
            query += "AND mr.request_status = :request_status "
            params["request_status"] = request_status
        if priority:
            query += "AND mr.priority = :priority "
            params["priority"] = priority
        if apartment_id is not None:
            query += "AND mr.apartment_id = :apartment_id "
            params["apartment_id"] = apartment_id
        if office_id is not None:
            query += "AND b.office_id = :office_id "
            params["office_id"] = office_id
        query += "ORDER BY mr.id DESC"

        rows = self._session.execute(text(query), params).all()
        return [
            MaintenanceRequestRecord(
                id=int(row.id),
                apartment_id=int(row.apartment_id),
                apartment_label=str(row.apartment_label),
                tenant_id=int(row.tenant_id) if row.tenant_id is not None else None,
                reported_by_employee_id=(
                    int(row.reported_by_employee_id) if row.reported_by_employee_id is not None else None
                ),
                description=str(row.description),
                priority=str(row.priority),
                request_status=str(row.request_status),
                date_reported=row.date_reported,
                scheduled_date=row.scheduled_date,
                resolved_date=row.resolved_date,
                resolved_cost=float(row.resolved_cost) if row.resolved_cost is not None else None,
                time_taken_hours=float(row.time_taken_hours) if row.time_taken_hours is not None else None,
                reporter_label=str(row.reporter_label).strip() if row.reporter_label is not None else None,
            )
            for row in rows
        ]

    def update_request_status(self, request_id: int, request_status: str) -> None:
        self._session.execute(
            text("UPDATE maintenance_request SET request_status = :status WHERE id = :id"),
            {"id": request_id, "status": request_status},
        )

    def update_request_schedule(self, request_id: int, scheduled_date: date, request_status: str) -> None:
        self._session.execute(
            text(
                "UPDATE maintenance_request "
                "SET scheduled_date = :scheduled_date, request_status = :request_status "
                "WHERE id = :id"
            ),
            {"id": request_id, "scheduled_date": scheduled_date, "request_status": request_status},
        )

    def update_request_resolution(
        self,
        request_id: int,
        resolved_date: date,
        resolved_cost: float,
        time_taken_hours: float,
        request_status: str,
    ) -> None:
        self._session.execute(
            text(
                "UPDATE maintenance_request "
                "SET resolved_date = :resolved_date, resolved_cost = :resolved_cost, "
                "time_taken_hours = :time_taken_hours, request_status = :request_status "
                "WHERE id = :id"
            ),
            {
                "id": request_id,
                "resolved_date": resolved_date,
                "resolved_cost": resolved_cost,
                "time_taken_hours": time_taken_hours,
                "request_status": request_status,
            },
        )

    def create_work_order(
        self,
        maintenance_request_id: int,
        assigned_to_employee_id: int,
        scheduled_start: datetime,
        scheduled_end: datetime,
        status: str = "ASSIGNED",
    ) -> int:
        self._session.execute(
            text(
                "INSERT INTO work_order "
                "(maintenance_request_id, assigned_to_employee_id, scheduled_start, scheduled_end, status) "
                "VALUES (:maintenance_request_id, :assigned_to_employee_id, :scheduled_start, :scheduled_end, :status)"
            ),
            {
                "maintenance_request_id": maintenance_request_id,
                "assigned_to_employee_id": assigned_to_employee_id,
                "scheduled_start": scheduled_start,
                "scheduled_end": scheduled_end,
                "status": status,
            },
        )
        return int(self._session.execute(text("SELECT LAST_INSERT_ID() AS id")).scalar_one())

    def get_work_order_by_id(
        self,
        work_order_id: int,
        office_id: int | None = None,
    ) -> WorkOrderRecord | None:
        query = (
            "SELECT wo.id, wo.maintenance_request_id, wo.assigned_to_employee_id, "
            "wo.scheduled_start, wo.scheduled_end, wo.status "
            "FROM work_order wo "
            "JOIN maintenance_request mr ON mr.id = wo.maintenance_request_id "
            "JOIN apartment ap ON ap.id = mr.apartment_id "
            "JOIN building b ON b.id = ap.building_id "
            "WHERE wo.id = :id "
        )
        params: dict[str, object] = {"id": work_order_id}
        if office_id is not None:
            query += "AND b.office_id = :office_id "
            params["office_id"] = office_id
        row = self._session.execute(text(query), params).first()
        if row is None:
            return None
        return WorkOrderRecord(
            id=int(row.id),
            maintenance_request_id=int(row.maintenance_request_id),
            assigned_to_employee_id=int(row.assigned_to_employee_id),
            scheduled_start=row.scheduled_start,
            scheduled_end=row.scheduled_end,
            status=str(row.status),
        )

    def list_work_orders_for_request(
        self,
        request_id: int,
        office_id: int | None = None,
    ) -> list[WorkOrderRecord]:
        query = (
            "SELECT wo.id, wo.maintenance_request_id, wo.assigned_to_employee_id, "
            "wo.scheduled_start, wo.scheduled_end, wo.status "
            "FROM work_order wo "
            "JOIN maintenance_request mr ON mr.id = wo.maintenance_request_id "
            "JOIN apartment ap ON ap.id = mr.apartment_id "
            "JOIN building b ON b.id = ap.building_id "
            "WHERE wo.maintenance_request_id = :request_id "
        )
        params: dict[str, object] = {"request_id": request_id}
        if office_id is not None:
            query += "AND b.office_id = :office_id "
            params["office_id"] = office_id
        query += "ORDER BY wo.id DESC"
        rows = self._session.execute(text(query), params).all()
        return [
            WorkOrderRecord(
                id=int(row.id),
                maintenance_request_id=int(row.maintenance_request_id),
                assigned_to_employee_id=int(row.assigned_to_employee_id),
                scheduled_start=row.scheduled_start,
                scheduled_end=row.scheduled_end,
                status=str(row.status),
            )
            for row in rows
        ]

    def update_work_order_status(self, work_order_id: int, status: str) -> None:
        self._session.execute(
            text("UPDATE work_order SET status = :status WHERE id = :id"),
            {"id": work_order_id, "status": status},
        )

    def employee_has_schedule_conflict(
        self,
        assigned_to_employee_id: int,
        scheduled_start: datetime,
        scheduled_end: datetime,
    ) -> bool:
        row = self._session.execute(
            text(
                "SELECT 1 "
                "FROM work_order "
                "WHERE assigned_to_employee_id = :assigned_to_employee_id "
                "AND status IN ('NEW', 'ASSIGNED', 'IN_PROGRESS') "
                "AND scheduled_start IS NOT NULL "
                "AND scheduled_end IS NOT NULL "
                "AND :scheduled_start < scheduled_end "
                "AND :scheduled_end > scheduled_start "
                "LIMIT 1"
            ),
            {
                "assigned_to_employee_id": assigned_to_employee_id,
                "scheduled_start": scheduled_start,
                "scheduled_end": scheduled_end,
            },
        ).first()
        return row is not None

    def add_work_log(
        self,
        work_order_id: int,
        started_at: datetime,
        ended_at: datetime,
        minutes_spent: int,
        notes: str | None,
    ) -> int:
        self._session.execute(
            text(
                "INSERT INTO work_log (work_order_id, started_at, ended_at, minutes_spent, notes) "
                "VALUES (:work_order_id, :started_at, :ended_at, :minutes_spent, :notes)"
            ),
            {
                "work_order_id": work_order_id,
                "started_at": started_at,
                "ended_at": ended_at,
                "minutes_spent": minutes_spent,
                "notes": notes,
            },
        )
        return int(self._session.execute(text("SELECT LAST_INSERT_ID() AS id")).scalar_one())

    def total_minutes_for_request(self, request_id: int) -> int:
        row = self._session.execute(
            text(
                "SELECT COALESCE(SUM(wl.minutes_spent), 0) AS total_minutes "
                "FROM work_order wo "
                "LEFT JOIN work_log wl ON wl.work_order_id = wo.id "
                "WHERE wo.maintenance_request_id = :request_id"
            ),
            {"request_id": request_id},
        ).first()
        if row is None:
            return 0
        return int(row.total_minutes or 0)

    def has_open_work_orders(self, request_id: int) -> bool:
        row = self._session.execute(
            text(
                "SELECT 1 FROM work_order "
                "WHERE maintenance_request_id = :request_id "
                "AND status IN ('NEW', 'ASSIGNED', 'IN_PROGRESS') "
                "LIMIT 1"
            ),
            {"request_id": request_id},
        ).first()
        return row is not None

    def list_apartment_options(self, office_id: int | None = None) -> list[OptionRecord]:
        query = (
            "SELECT ap.id, CONCAT(ap.apartment_number, ' - ', b.building_name, ' (#', ap.id, ')') AS label "
            "FROM apartment ap "
            "JOIN building b ON b.id = ap.building_id "
            "WHERE 1=1 "
        )
        params: dict[str, object] = {}
        if office_id is not None:
            query += "AND b.office_id = :office_id "
            params["office_id"] = office_id
        query += "ORDER BY b.building_name, ap.apartment_number"
        rows = self._session.execute(text(query), params).all()
        return [OptionRecord(id=int(row.id), label=str(row.label)) for row in rows]

    def list_tenant_options(self, office_id: int | None = None) -> list[OptionRecord]:
        office_filter = ""
        params: dict[str, object] = {}
        if office_id is not None:
            office_filter = (
                "WHERE EXISTS ("
                "SELECT 1 FROM lease_agreement l "
                "JOIN apartment ap ON ap.id = l.apartment_id "
                "JOIN building b ON b.id = ap.building_id "
                "WHERE l.tenant_id = t.id AND b.office_id = :office_id)"
            )
            params["office_id"] = office_id
        if self._table_exists("tenant_profile"):
            rows = self._session.execute(
                text(
                    "SELECT t.id, "
                    "CONCAT(COALESCE(tp.first_name, 'Tenant'), ' ', COALESCE(tp.last_name, ''), ' (#', t.id, ')') AS label "
                    "FROM tenant t "
                    "LEFT JOIN tenant_profile tp ON tp.tenant_id = t.id "
                    f"{office_filter} "
                    "ORDER BY t.id"
                ),
                params,
            ).all()
        elif self._table_exists("tenant_info"):
            rows = self._session.execute(
                text(
                    "SELECT t.id, "
                    "CONCAT(COALESCE(ti.first_name, 'Tenant'), ' ', COALESCE(ti.last_name, ''), ' (#', t.id, ')') AS label "
                    "FROM tenant t "
                    "LEFT JOIN tenant_info ti ON ti.tenant_id = t.id "
                    f"{office_filter} "
                    "ORDER BY t.id"
                ),
                params,
            ).all()
        else:
            rows = self._session.execute(
                text(
                    "SELECT t.id, CONCAT('Tenant (#', t.id, ')') AS label "
                    "FROM tenant t "
                    f"{office_filter} "
                    "ORDER BY t.id"
                ),
                params,
            ).all()
        return [OptionRecord(id=int(row.id), label=str(row.label).strip()) for row in rows]

    def list_maintenance_staff_options(self, office_id: int | None = None) -> list[OptionRecord]:
        office_where = ""
        params: dict[str, object] = {}
        if office_id is not None:
            office_where = "AND e.office_id = :office_id "
            params["office_id"] = office_id
        if self._table_exists("employee_role_assignment") and self._table_exists("role"):
            rows = self._session.execute(
                text(
                    "SELECT DISTINCT e.id, CONCAT(e.first_name, ' ', e.last_name, ' (#', e.id, ')') AS label "
                    "FROM employee e "
                    "JOIN employee_role_assignment era ON era.employee_id = e.id "
                    "JOIN role r ON r.id = era.role_id "
                    "WHERE r.code IN ('MAINTENANCE', 'MAINTENANCE_STAFF') "
                    f"{office_where}"
                    "ORDER BY label"
                ),
                params,
            ).all()
        else:
            rows = self._session.execute(
                text(
                    "SELECT e.id, CONCAT(e.first_name, ' ', e.last_name, ' (#', e.id, ')') AS label "
                    "FROM employee e "
                    "WHERE 1=1 "
                    f"{office_where}"
                    "ORDER BY e.first_name, e.last_name"
                ),
                params,
            ).all()
        return [OptionRecord(id=int(row.id), label=str(row.label)) for row in rows]
