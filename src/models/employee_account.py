"""Author: Quang - 25037726"""

from __future__ import annotations

from datetime import datetime


class EmployeeAccount:
    def __init__(
        self,
        account_id: int,
        employee_id: int,
        created_at: datetime | None = None,
    ) -> None:
        self._account_id = account_id
        self._employee_id = employee_id
        self._created_at = created_at

    @property
    def account_id(self) -> int:
        return self._account_id

    @property
    def employee_id(self) -> int:
        return self._employee_id

    @property
    def created_at(self) -> datetime | None:
        return self._created_at
