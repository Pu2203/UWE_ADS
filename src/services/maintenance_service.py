# Author: Suyog Thapa - 24004906

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal

from src.core.exceptions import NotFoundError, OperationNotAllowedError, ValidationError
from src.database.session_manager import get_session
from src.models.maintenance_request import MaintenanceRequest
from src.repositories.maintenance_repository import MaintenanceRepository
from src.repositories.maintenance_repository import MaintenanceRequestRecord
from src.repositories.maintenance_repository import OptionRecord
from src.repositories.maintenance_repository import WorkOrderRecord


@dataclass
class MaintenanceRequestData:
    apartment_id: int
    description: str
    priority: str
    date_reported: date
    tenant_id: int | None = None
    reported_by_employee_id: int | None = None


@dataclass
class ScheduleMaintenanceData:
    request_id: int
    assigned_to_employee_id: int
    scheduled_start: datetime
    scheduled_end: datetime


@dataclass
class ResolveMaintenanceData:
    request_id: int
    resolved_cost: Decimal
    time_taken_hours: Decimal
    resolved_date: date | None = None


@dataclass
class MaintenanceRequestRow:
    id: int
    apartment_label: str
    priority: str
    request_status: str
    date_reported: date
    scheduled_date: date | None
    resolved_date: date | None
    resolved_cost: Decimal | None
    time_taken_hours: Decimal | None
    description: str
    reporter_label: str | None = None


@dataclass
class WorkOrderRow:
    id: int
    maintenance_request_id: int
    assigned_to_employee_id: int
    scheduled_start: datetime | None
    scheduled_end: datetime | None
    status: str


@dataclass
class OptionRow:
    id: int
    label: str


class MaintenanceService:
    WORK_ORDER_STARTABLE_STATUSES = {"NEW", "ASSIGNED"}
    WORK_ORDER_COMPLETABLE_STATUSES = {"NEW", "ASSIGNED", "IN_PROGRESS"}
    LOCATION_SCOPED_ROLES = {"front-desk", "maintenance", "finance"}

    def _resolve_scope_office_id(self, user_role: str | None, user_office_id: int | None) -> int | None:
        role = (user_role or "").strip().lower()
        if role in self.LOCATION_SCOPED_ROLES:
            if user_office_id is None:
                raise OperationNotAllowedError(
                    "Your account is not linked to an office. Please contact Admin."
                )
            return int(user_office_id)
        return None

    def create_request(
        self,
        data: MaintenanceRequestData,
        user_role: str | None = None,
        user_office_id: int | None = None,
        reporter_account_id: int | None = None,
    ) -> int:
        description = data.description.strip()
        priority = data.priority.strip().upper()
        scope_office_id = self._resolve_scope_office_id(user_role, user_office_id)

        if not description:
            raise ValidationError("Maintenance description is required.")
        if priority not in MaintenanceRequest.VALID_PRIORITIES:
            allowed = ", ".join(sorted(MaintenanceRequest.VALID_PRIORITIES))
            raise ValidationError(f"Priority must be one of: {allowed}")

        with get_session() as session:
            repo = MaintenanceRepository(session)
            reported_by_employee_id = data.reported_by_employee_id
            if reporter_account_id is not None:
                reported_by_employee_id = repo.get_employee_id_by_account(
                    reporter_account_id,
                    office_id=scope_office_id,
                )
                if reported_by_employee_id is None:
                    raise NotFoundError(
                        "Current account is not linked to an employee in the current office."
                    )
            if not repo.apartment_exists(data.apartment_id, office_id=scope_office_id):
                raise NotFoundError(f"Apartment {data.apartment_id} not found.")
            if data.tenant_id is not None and not repo.tenant_exists(data.tenant_id):
                raise NotFoundError(f"Tenant {data.tenant_id} not found.")
            if reported_by_employee_id is not None and not repo.employee_exists(
                reported_by_employee_id,
                office_id=scope_office_id,
            ):
                raise NotFoundError(f"Employee {reported_by_employee_id} not found.")

            return repo.create_request(
                apartment_id=data.apartment_id,
                tenant_id=data.tenant_id,
                reported_by_employee_id=reported_by_employee_id,
                description=description,
                priority=priority,
                date_reported=data.date_reported,
            )

    def schedule_request(
        self,
        data: ScheduleMaintenanceData,
        user_role: str | None = None,
        user_office_id: int | None = None,
    ) -> int:
        scope_office_id = self._resolve_scope_office_id(user_role, user_office_id)
        if data.scheduled_end <= data.scheduled_start:
            raise ValidationError("Scheduled end time must be after scheduled start time.")

        with get_session() as session:
            repo = MaintenanceRepository(session)
            request_record = repo.get_request_by_id(data.request_id, office_id=scope_office_id)
            if request_record is None:
                raise NotFoundError(f"Maintenance request {data.request_id} not found.")
            if not repo.employee_exists(data.assigned_to_employee_id, office_id=scope_office_id):
                raise NotFoundError(f"Employee {data.assigned_to_employee_id} not found.")
            if request_record.request_status in {"RESOLVED", "CLOSED"}:
                raise OperationNotAllowedError(
                    "Cannot schedule a maintenance request that is already resolved or closed."
                )
            if repo.employee_has_schedule_conflict(
                data.assigned_to_employee_id,
                data.scheduled_start,
                data.scheduled_end,
            ):
                raise OperationNotAllowedError(
                    "This maintenance staff member is already assigned during that time."
                )

            domain = self._to_domain(request_record)
            domain.schedule(data.scheduled_start.date())
            repo.update_request_schedule(
                request_id=request_record.id,
                scheduled_date=domain.scheduled_date or data.scheduled_start.date(),
                request_status=domain.request_status,
            )
            return repo.create_work_order(
                maintenance_request_id=request_record.id,
                assigned_to_employee_id=data.assigned_to_employee_id,
                scheduled_start=data.scheduled_start,
                scheduled_end=data.scheduled_end,
                status="ASSIGNED",
            )

    def start_work_order(
        self,
        work_order_id: int,
        user_role: str | None = None,
        user_office_id: int | None = None,
    ) -> None:
        scope_office_id = self._resolve_scope_office_id(user_role, user_office_id)
        with get_session() as session:
            repo = MaintenanceRepository(session)
            work_order = repo.get_work_order_by_id(work_order_id, office_id=scope_office_id)
            if work_order is None:
                raise NotFoundError(f"Work order {work_order_id} not found.")
            if work_order.status not in self.WORK_ORDER_STARTABLE_STATUSES:
                raise OperationNotAllowedError(
                    f"Cannot start work order from status {work_order.status}."
                )

            request_record = repo.get_request_by_id(
                work_order.maintenance_request_id,
                office_id=scope_office_id,
            )
            if request_record is None:
                raise NotFoundError(
                    f"Maintenance request {work_order.maintenance_request_id} not found."
                )

            domain = self._to_domain(request_record)
            domain.start_progress()
            repo.update_request_status(request_record.id, domain.request_status)
            repo.update_work_order_status(work_order.id, "IN_PROGRESS")

    def complete_work_order(
        self,
        work_order_id: int,
        user_role: str | None = None,
        user_office_id: int | None = None,
    ) -> None:
        scope_office_id = self._resolve_scope_office_id(user_role, user_office_id)
        with get_session() as session:
            repo = MaintenanceRepository(session)
            work_order = repo.get_work_order_by_id(work_order_id, office_id=scope_office_id)
            if work_order is None:
                raise NotFoundError(f"Work order {work_order_id} not found.")
            if work_order.status not in self.WORK_ORDER_COMPLETABLE_STATUSES:
                raise OperationNotAllowedError(
                    f"Cannot complete work order from status {work_order.status}."
                )
            repo.update_work_order_status(work_order.id, "DONE")

    def add_work_log_for_minutes(
        self,
        work_order_id: int,
        minutes: int,
        notes: str | None = None,
        user_role: str | None = None,
        user_office_id: int | None = None,
    ) -> int:
        if minutes <= 0:
            raise ValidationError("Work log minutes must be greater than zero.")
        scope_office_id = self._resolve_scope_office_id(user_role, user_office_id)

        with get_session() as session:
            repo = MaintenanceRepository(session)
            work_order = repo.get_work_order_by_id(work_order_id, office_id=scope_office_id)
            if work_order is None:
                raise NotFoundError(f"Work order {work_order_id} not found.")
            if work_order.status not in {"IN_PROGRESS", "DONE"}:
                raise OperationNotAllowedError(
                    "Work logs can only be added for IN_PROGRESS or DONE work orders."
                )

            ended_at = datetime.now()
            started_at = ended_at - timedelta(minutes=minutes)
            return repo.add_work_log(
                work_order_id=work_order_id,
                started_at=started_at,
                ended_at=ended_at,
                minutes_spent=minutes,
                notes=(notes or "").strip() or None,
            )

    def resolve_request(
        self,
        data: ResolveMaintenanceData,
        user_role: str | None = None,
        user_office_id: int | None = None,
    ) -> None:
        if data.resolved_cost < 0:
            raise ValidationError("Resolved cost cannot be negative.")
        if data.time_taken_hours < 0:
            raise ValidationError("Time taken hours cannot be negative.")
        scope_office_id = self._resolve_scope_office_id(user_role, user_office_id)

        with get_session() as session:
            repo = MaintenanceRepository(session)
            request_record = repo.get_request_by_id(data.request_id, office_id=scope_office_id)
            if request_record is None:
                raise NotFoundError(f"Maintenance request {data.request_id} not found.")
            if repo.has_open_work_orders(data.request_id):
                raise OperationNotAllowedError(
                    "All work orders must be DONE or CANCELLED before resolving the request."
                )

            domain = self._to_domain(request_record)
            domain.mark_resolved(data.resolved_cost, data.time_taken_hours)
            resolved_date = data.resolved_date or domain.resolved_date or date.today()

            repo.update_request_resolution(
                request_id=request_record.id,
                resolved_date=resolved_date,
                resolved_cost=float(data.resolved_cost),
                time_taken_hours=float(data.time_taken_hours),
                request_status=domain.request_status,
            )

    def close_request(
        self,
        request_id: int,
        user_role: str | None = None,
        user_office_id: int | None = None,
    ) -> None:
        scope_office_id = self._resolve_scope_office_id(user_role, user_office_id)
        with get_session() as session:
            repo = MaintenanceRepository(session)
            request_record = repo.get_request_by_id(request_id, office_id=scope_office_id)
            if request_record is None:
                raise NotFoundError(f"Maintenance request {request_id} not found.")

            domain = self._to_domain(request_record)
            domain.close()
            repo.update_request_status(request_id, domain.request_status)

    def list_requests(
        self,
        request_status: str | None = None,
        priority: str | None = None,
        apartment_id: int | None = None,
        user_role: str | None = None,
        user_office_id: int | None = None,
    ) -> list[MaintenanceRequestRow]:
        scope_office_id = self._resolve_scope_office_id(user_role, user_office_id)
        with get_session() as session:
            repo = MaintenanceRepository(session)
            records = repo.list_requests(
                request_status=request_status,
                priority=priority,
                apartment_id=apartment_id,
                office_id=scope_office_id,
            )
            return [self._to_request_row(item) for item in records]

    def list_work_orders(
        self,
        request_id: int,
        user_role: str | None = None,
        user_office_id: int | None = None,
    ) -> list[WorkOrderRow]:
        scope_office_id = self._resolve_scope_office_id(user_role, user_office_id)
        with get_session() as session:
            repo = MaintenanceRepository(session)
            records = repo.list_work_orders_for_request(request_id, office_id=scope_office_id)
            return [self._to_work_order_row(item) for item in records]

    def list_apartment_options(
        self,
        user_role: str | None = None,
        user_office_id: int | None = None,
    ) -> list[OptionRow]:
        scope_office_id = self._resolve_scope_office_id(user_role, user_office_id)
        with get_session() as session:
            repo = MaintenanceRepository(session)
            return [self._to_option_row(item) for item in repo.list_apartment_options(office_id=scope_office_id)]

    def list_tenant_options(
        self,
        user_role: str | None = None,
        user_office_id: int | None = None,
    ) -> list[OptionRow]:
        scope_office_id = self._resolve_scope_office_id(user_role, user_office_id)
        with get_session() as session:
            repo = MaintenanceRepository(session)
            return [self._to_option_row(item) for item in repo.list_tenant_options(office_id=scope_office_id)]

    def list_staff_options(
        self,
        user_role: str | None = None,
        user_office_id: int | None = None,
    ) -> list[OptionRow]:
        scope_office_id = self._resolve_scope_office_id(user_role, user_office_id)
        with get_session() as session:
            repo = MaintenanceRepository(session)
            return [
                self._to_option_row(item)
                for item in repo.list_maintenance_staff_options(office_id=scope_office_id)
            ]

    @staticmethod
    def _to_domain(record: MaintenanceRequestRecord) -> MaintenanceRequest:
        return MaintenanceRequest(
            request_id=record.id,
            apartment_id=record.apartment_id,
            description=record.description,
            priority=record.priority,
            request_status=record.request_status,
            date_reported=record.date_reported,
            scheduled_date=record.scheduled_date,
            resolved_date=record.resolved_date,
            resolved_cost=Decimal(str(record.resolved_cost))
            if record.resolved_cost is not None
            else None,
            time_taken_hours=Decimal(str(record.time_taken_hours))
            if record.time_taken_hours is not None
            else None,
        )

    @staticmethod
    def _to_request_row(record: MaintenanceRequestRecord) -> MaintenanceRequestRow:
        return MaintenanceRequestRow(
            id=record.id,
            apartment_label=record.apartment_label,
            priority=record.priority,
            request_status=record.request_status,
            date_reported=record.date_reported,
            scheduled_date=record.scheduled_date,
            resolved_date=record.resolved_date,
            resolved_cost=Decimal(str(record.resolved_cost))
            if record.resolved_cost is not None
            else None,
            time_taken_hours=Decimal(str(record.time_taken_hours))
            if record.time_taken_hours is not None
            else None,
            description=record.description,
            reporter_label=getattr(record, "reporter_label", None),
        )

    @staticmethod
    def _to_work_order_row(record: WorkOrderRecord) -> WorkOrderRow:
        return WorkOrderRow(
            id=record.id,
            maintenance_request_id=record.maintenance_request_id,
            assigned_to_employee_id=record.assigned_to_employee_id,
            scheduled_start=record.scheduled_start,
            scheduled_end=record.scheduled_end,
            status=record.status,
        )

    @staticmethod
    def _to_option_row(record: OptionRecord) -> OptionRow:
        return OptionRow(id=record.id, label=record.label)
