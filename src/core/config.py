from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class AppConfig:
	app_name: str
	app_version: str
	database_url: str
	log_file_path: Path


def load_config() -> AppConfig:
	database_path = PROJECT_ROOT / "database" / "pams.db"
	log_file_path = PROJECT_ROOT / "outputs" / "logs" / "app.log"

	return AppConfig(
		app_name="Paragon Apartment Management System",
		app_version="0.1.0",
		database_url=f"sqlite:///{database_path.as_posix()}",
		log_file_path=log_file_path,
	)
