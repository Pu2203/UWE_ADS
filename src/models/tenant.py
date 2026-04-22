from __future__ import annotations

from datetime import date


class Tenant:
    def __init__(
        self,
        tenant_id: int,
        first_name: str,
        last_name: str,
        email: str,
        phone: str | None,
        ni_cipher: str | None,
        ni_hash: str | None,
        dob: date | None,
        occupation: str | None,
        status: str,
    ) -> None:
        self._tenant_id = tenant_id
        self._first_name = first_name
        self._last_name = last_name
        self._email = email
        self._phone = phone
        self._ni_cipher = ni_cipher
        self._ni_hash = ni_hash
        self._dob = dob
        self._occupation = occupation
        self._status = status

    def request_early_termination(self) -> bool:
        return self._status == "ACTIVE"

    def update_contact_details(self, email: str | None = None, phone: str | None = None) -> None:
        if email is not None:
            self._email = email
        if phone is not None:
            self._phone = phone

    def get_payment_history(self) -> list[dict[str, object]]:
        return []