from __future__ import annotations

import importlib
import sqlite3
from pathlib import Path
from typing import Any

SQLALCHEMY_AVAILABLE = importlib.util.find_spec("sqlalchemy") is not None


class SQLiteConnectionWrapper:
	def __init__(self, sqlite_file_path: Path) -> None:
		self.sqlite_file_path = sqlite_file_path


def _extract_sqlite_path(database_url: str) -> Path:
	if database_url.startswith("sqlite:///"):
		raw_path = database_url.replace("sqlite:///", "", 1)
		return Path(raw_path)
	raise ValueError("Only sqlite URLs are supported in fallback mode")


def create_db_engine(database_url: str) -> Any:
	if SQLALCHEMY_AVAILABLE:
		sqlalchemy_module = importlib.import_module("sqlalchemy")
		return sqlalchemy_module.create_engine(database_url, future=True)

	sqlite_path = _extract_sqlite_path(database_url)
	sqlite_path.parent.mkdir(parents=True, exist_ok=True)
	return SQLiteConnectionWrapper(sqlite_path)


def create_session_factory(engine: Any) -> Any:
	if not SQLALCHEMY_AVAILABLE:
		raise RuntimeError("Session factory requires SQLAlchemy")

	orm_module = importlib.import_module("sqlalchemy.orm")
	return orm_module.sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)


def check_connection(engine: Any) -> tuple[bool, str]:
	if not SQLALCHEMY_AVAILABLE and isinstance(engine, SQLiteConnectionWrapper):
		try:
			with sqlite3.connect(engine.sqlite_file_path) as connection:
				cursor = connection.cursor()
				cursor.execute("SELECT 1")
				cursor.fetchone()
			return True, "Database connection successful (sqlite fallback)"
		except sqlite3.Error as error:
			return False, f"Database connection failed: {error}"

	try:
		sqlalchemy_module = importlib.import_module("sqlalchemy")
		with engine.connect() as connection:
			connection.execute(sqlalchemy_module.text("SELECT 1"))
		return True, "Database connection successful"
	except Exception as error:
		return False, f"Database connection failed: {error}"
