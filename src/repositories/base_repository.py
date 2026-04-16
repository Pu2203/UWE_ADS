from __future__ import annotations

from typing import Generic, TypeVar

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.models.base import Base

T = TypeVar("T", bound=Base)

# Generic repository for CRUD operations on SQLAlchemy models.
class BaseRepository(Generic[T]):
    def __init__(self, session: Session, model_class: type[T]) -> None:
        self._session = session
        self._model = model_class

    def get_by_id(self, record_id: int) -> T | None:
        return self._session.get(self._model, record_id)

    def get_all(self) -> list[T]:
        return list(self._session.scalars(select(self._model)))

    def add(self, record: T) -> T:
        self._session.add(record)
        self._session.flush()
        return record

    def delete(self, record: T) -> None:
        self._session.delete(record)
        self._session.flush()
