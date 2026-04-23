"""Author: Quang - 25037726"""

from __future__ import annotations

from datetime import datetime


class EmployeeRoleAssignment:
    def __init__(
        self,
        assignment_id: int,
        employee_id: int,
        role_id: int,
        office_id: int | None = None,
        assigned_at: datetime | None = None,
    ) -> None:
        self._assignment_id = assignment_id
        self._employee_id = employee_id
        self._role_id = role_id
        self._office_id = office_id
        self._assigned_at = assigned_at

    @property
    def assignment_id(self) -> int:
        return self._assignment_id

    @property
    def employee_id(self) -> int:
        return self._employee_id

    @property
    def role_id(self) -> int:
        return self._role_id

    @property
    def office_id(self) -> int | None:
        return self._office_id

    @property
    def assigned_at(self) -> datetime | None:
        return self._assigned_at
