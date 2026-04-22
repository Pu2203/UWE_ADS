from __future__ import annotations

from datetime import date
from decimal import Decimal

from src.core.exceptions import OperationNotAllowedError, ValidationError


class MaintenanceRequest:
    VALID_PRIORITIES = {"LOW", "MEDIUM", "HIGH", "CRITICAL"}
    VALID_STATUSES = {"NEW", "SCHEDULED", "IN_PROGRESS", "RESOLVED", "CLOSED"}
    ALLOWED_TRANSITIONS: dict[str, set[str]] = {
        "NEW": {"SCHEDULED"},
        "SCHEDULED": {"IN_PROGRESS", "RESOLVED"},
        "IN_PROGRESS": {"RESOLVED"},
        "RESOLVED": {"CLOSED"},
        "CLOSED": set(),
    }

    def __init__(
        self,
        request_id: int,
        apartment_id: int,
        description: str,
        priority: str,
        request_status: str,
        date_reported: date,
        scheduled_date: date | None,
        resolved_cost: Decimal | None,
        resolved_date: date | None,
        time_taken_hours: Decimal | None,
    ) -> None:
        self._request_id = request_id
        self._apartment_id = apartment_id
        self._description = description
        self._priority = priority
        self._request_status = request_status
        self._date_reported = date_reported
        self._scheduled_date = scheduled_date
        self._resolved_cost = resolved_cost
        self._resolved_date = resolved_date
        self._time_taken_hours = time_taken_hours

        if self._priority not in self.VALID_PRIORITIES:
            raise ValidationError(f"Invalid priority '{self._priority}'.")
        if self._request_status not in self.VALID_STATUSES:
            raise ValidationError(f"Invalid request status '{self._request_status}'.")

    @property
    def request_id(self) -> int:
        return self._request_id

    @property
    def apartment_id(self) -> int:
        return self._apartment_id

    @property
    def request_status(self) -> str:
        return self._request_status

    @property
    def scheduled_date(self) -> date | None:
        return self._scheduled_date

    @property
    def resolved_date(self) -> date | None:
        return self._resolved_date

    @property
    def resolved_cost(self) -> Decimal | None:
        return self._resolved_cost

    @property
    def time_taken_hours(self) -> Decimal | None:
        return self._time_taken_hours

    def transition_to(self, target_status: str) -> None:
        if target_status not in self.VALID_STATUSES:
            raise ValidationError(f"Invalid target status '{target_status}'.")
        allowed = self.ALLOWED_TRANSITIONS.get(self._request_status, set())
        if target_status not in allowed:
            raise OperationNotAllowedError(
                f"Cannot transition maintenance request from {self._request_status} to {target_status}."
            )
        self._request_status = target_status

    def schedule(self, date_value: date) -> None:
        if date_value is None:
            raise ValidationError("Scheduled date is required.")
        self.transition_to("SCHEDULED")
        self._scheduled_date = date_value

    def start_progress(self) -> None:
        self.transition_to("IN_PROGRESS")

    def mark_resolved(self, cost: Decimal, time_taken_hours: Decimal) -> None:
        if cost < 0:
            raise ValidationError("Resolved cost cannot be negative.")
        if time_taken_hours < 0:
            raise ValidationError("Time taken cannot be negative.")
        self.transition_to("RESOLVED")
        self._resolved_cost = cost
        self._time_taken_hours = time_taken_hours
        self._resolved_date = date.today()

    def close(self) -> None:
        self.transition_to("CLOSED")
