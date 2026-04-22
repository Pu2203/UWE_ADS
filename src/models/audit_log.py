from __future__ import annotations

from datetime import datetime


class AuditLog:
    def __init__(
        self,
        log_id: str,
        timestamp: datetime,
        activity: str,
        entity_type: str,
        entity_id: str,
        description: str,
        status: str,
        office_id: str,
    ) -> None:
        self._log_id = log_id
        self._timestamp = timestamp
        self._activity = activity
        self._entity_type = entity_type
        self._entity_id = entity_id
        self._description = description
        self._status = status
        self._office_id = office_id

    def record_event(self) -> None:
        self._timestamp = datetime.now()

    def view_log_details(self) -> str:
        return f"[{self._timestamp}] {self._activity} {self._entity_type}:{self._entity_id}"
