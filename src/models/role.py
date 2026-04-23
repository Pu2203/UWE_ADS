"""Author: Quang - 25037726"""
from __future__ import annotations
class Role:
    def __init__(
        self,
        role_id: int,
        code: str,
        name: str,
        description: str | None = None,
    ) -> None:
        self._role_id = role_id
        self._code = code
        self._name = name
        self._description = description

    @property
    def role_id(self) -> int:
        return self._role_id

    @property
    def code(self) -> str:
        return self._code

    @property
    def name(self) -> str:
        return self._name

    @property
    def description(self) -> str | None:
        return self._description
