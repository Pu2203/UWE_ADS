from __future__ import annotations

from datetime import date
from decimal import Decimal


class MaintenanceRequest:
    def __init__(
        self,
        request_id: int,
        description: str,
        priority: str,
        request_status: str,
        date_reported: date,
        scheduled_date: date | None,
        resolved_date: date | None,
        time_taken_hours: Decimal | None,
    ) -> None:
        self._request_id = request_id
        self._description = description
        self._priority = priority
        self._request_status = request_status
        self._date_reported = date_reported
        self._scheduled_date = scheduled_date
        self._resolved_date = resolved_date
        self._time_taken_hours = time_taken_hours
        self._assigned_staff_id: int | None = None
        self._resolved_cost: Decimal | None = None

    def assign_staff(self, employee_id: int) -> None:
        self._assigned_staff_id = employee_id

    def schedule(self, date_value: date) -> None:
        self._scheduled_date = date_value
        self._request_status = "SCHEDULED"

    def mark_resolved(self, cost: Decimal, time_taken_hours: Decimal) -> None:
        self._resolved_cost = cost
        self._time_taken_hours = time_taken_hours
        self._request_status = "RESOLVED"
