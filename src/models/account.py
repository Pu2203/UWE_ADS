from __future__ import annotations

from datetime import datetime


class Account:
    def __init__(
        self,
        account_id: int,
        username: str,
        password_hash: str,
        status: str,
        account_type: str,
        login_time: datetime | None = None,
    ) -> None:
        self._account_id = account_id
        self._username = username
        self._password_hash = password_hash
        self._status = status
        self._account_type = account_type
        self._login_time = login_time

    @property
    def account_id(self) -> int:
        return self._account_id

    @property
    def username(self) -> str:
        return self._username

    @property
    def password_hash(self) -> str:
        return self._password_hash

    @password_hash.setter
    def password_hash(self, value: str) -> None:
        self._password_hash = value

    @property
    def status(self) -> str:
        return self._status

    @status.setter
    def status(self, value: str) -> None:
        self._status = value

    @property
    def account_type(self) -> str:
        return self._account_type

    @property
    def login_time(self) -> datetime | None:
        return self._login_time

    def login(self) -> bool:
        if self._status != "ACTIVE":
            return False
        self._login_time = datetime.now()
        return True

    def logout(self) -> None:
        self._login_time = None

    def change_role(self, account_type: str) -> None:
        self._account_type = account_type

    def reset_password(self, new_password_hash: str) -> None:
        self._password_hash = new_password_hash
