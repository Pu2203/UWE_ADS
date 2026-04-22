from __future__ import annotations

from datetime import datetime


class LatePaymentEvent:
    def __init__(self, detected_at: datetime, days_overdue: int, status: str) -> None:
        self._detected_at = detected_at
        self._days_overdue = days_overdue
        self._status = status

    def delete_late_payment(self) -> None:
        self._status = "RESOLVED"

    def close_late_case(self) -> None:
        self._status = "RESOLVED"
