from __future__ import annotations

import os
import urllib.parse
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

    db_user = os.getenv("DB_USER", "root")
    
    # FIX: This safely handles passwords with special characters like @
    raw_password = os.getenv("DB_PASSWORD", "Shikta@1216")
    db_password = urllib.parse.quote_plus(raw_password)
    
    db_host = os.getenv("DB_HOST", "localhost")
    db_port = os.getenv("DB_PORT", "3306")
    db_name = os.getenv("DB_NAME", "pams")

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