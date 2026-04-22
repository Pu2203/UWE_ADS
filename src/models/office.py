from __future__ import annotations



class Office:
    def __init__(
        self,
        office_id: int,
        office_name: str,
        phone: str | None,
        email: str | None,
        office_address: str,
        is_active: bool = True,
    ) -> None:
        self._office_id = office_id
        self._office_name = office_name
        self._phone = phone
        self._email = email
        self._office_address = office_address
        self._is_active = is_active

    def get_office_details(self) -> str:
        return f"{self._office_name} ({self._office_address})"
