from __future__ import annotations

from datetime import date


class Complaint:
    def __init__(
        self,
        complaint_id: int,
        description: str,
        date_submitted: date,
        complaint_status: str,
    ) -> None:
        self._complaint_id = complaint_id
        self._description = description
        self._date_submitted = date_submitted
        self._complaint_status = complaint_status

    def update_status(self, status: str) -> None:
        self._complaint_status = status

    def close_complaint(self) -> None:
        self._complaint_status = "CLOSED"
