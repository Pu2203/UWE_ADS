"""Author: Quang - 25037726"""

from __future__ import annotations

from datetime import date, datetime


class Employee:
    def __init__(
        self,
        employee_id: int,
        first_name: str,
        last_name: str,
        personal_email: str | None,
        business_email: str | None,
        phone: str | None,
        ni_cipher: bytes | None,
        employment_status: str,
        dob: date | None,
        hired_at: date,
        role: str,
        office_id: int,
    ) -> None:
        self._employee_id = employee_id
        self._first_name = first_name
        self._last_name = last_name
        self._personal_email = personal_email
        self._business_email = business_email
        self._phone = phone
        self._ni_cipher = ni_cipher
        self._employment_status = employment_status
        self._dob = dob
        self._hired_at = hired_at
        self._role = role
        self._office_id = office_id

    @property
    def employee_id(self) -> int:
        return self._employee_id

    @property
    def role(self) -> str:
        return self._role

    def update_profile(self, **changes: object) -> None:
        for key, value in changes.items():
            attr = f"_{key}"
            if hasattr(self, attr):
                setattr(self, attr, value)

    def view_profile(self) -> dict[str, object]:
        return {
            "employee_id": self._employee_id,
            "first_name": self._first_name,
            "last_name": self._last_name,
            "personal_email": self._personal_email,
            "business_email": self._business_email,
            "phone": self._phone,
            "employment_status": self._employment_status,
            "dob": self._dob,
            "hired_at": self._hired_at,
            "role": self._role,
            "office_id": self._office_id,
        }
