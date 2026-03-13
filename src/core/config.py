from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]

load_dotenv(PROJECT_ROOT / ".env")

@dataclass(frozen=True)
class AppConfig:
	app_name: str
	app_version: str
	database_url: str
	log_file_path: Path
 
# Load configuration from environment variables and defaults
def load_config() -> AppConfig:
	log_file_path = PROJECT_ROOT / "outputs" / "logs" / "app.log"

	db_user = os.getenv("DB_USER", "")
	db_password = os.getenv("DB_PASSWORD", "")
	db_host = os.getenv("DB_HOST", "")
	db_port = os.getenv("DB_PORT", "")
	db_name = os.getenv("DB_NAME", "")

	database_url = (
		f"mysql+pymysql://{db_user}:{db_password}"
		f"@{db_host}:{db_port}/{db_name}?charset=utf8mb4"
	)

	return AppConfig(
		app_name="Paragon Apartment Management System",
		app_version="0.1.0",
		database_url=database_url,
		log_file_path=log_file_path,
	)
