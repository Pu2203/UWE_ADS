from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class SessionUser:
    id: int
    username: str
    role: str
    office_id: int | None
    office_name: str | None
    city_name: str | None
    logged_in_at: datetime  


class SessionState:
    """In-memory authenticated session state for the desktop app runtime."""

    def __init__(self) -> None:
        self._current_user: SessionUser | None = None

    def set_current_user(self, user: SessionUser) -> None:
        self._current_user = user

    def clear(self) -> None:
        self._current_user = None

    def is_authenticated(self) -> bool:
        return self._current_user is not None

    def get_current_user(self) -> SessionUser | None:
        return self._current_user


session_state = SessionState()
