from __future__ import annotations

from contextlib import contextmanager
from typing import Generator

from sqlalchemy.orm import Session

from src.core.config import load_config
from src.database.connection import create_db_engine, create_session_factory

_config = load_config()
_engine = create_db_engine(_config.database_url)
_SessionFactory = create_session_factory(_engine)

# Simple helper function to get the engine instance
def get_engine():
    return _engine

# Provide a transactional scope around a series of operations.
@contextmanager
def get_session() -> Generator[Session, None, None]:
    """Provide a transactional database session.

    Usage::

        with get_session() as session:
            session.add(record)
    """
    session: Session = _SessionFactory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
