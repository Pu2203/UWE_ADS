"""Author: Quang - 25037726"""

from __future__ import annotations

from typing import Any

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

# Factory for creating SQLAlchemy engine instances
def create_db_engine(database_url: str) -> Any:
    return create_engine(
        database_url,
        pool_pre_ping=True,   # verify connections before use (handles dropped connections)
        pool_recycle=3600,    # recycle connections after 1 hour to avoid MySQL 8-hour timeout
        future=True,
    )

# Factory for creating SQLAlchemy session factories
def create_session_factory(engine: Any) -> Any:
    return sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)

# Simple connection test function
def check_connection(engine: Any) -> tuple[bool, str]:
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return True, "Database connection successful"
    except Exception as error:
        return False, f"Database connection failed: {error}"
