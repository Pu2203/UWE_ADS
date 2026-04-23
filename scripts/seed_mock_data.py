"""Author: Quang - 25037726"""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
	sys.path.insert(0, str(PROJECT_ROOT))

from src.database.init_db import init_db
from src.database.init_db import seed_data


def main() -> None:
	init_db()
	seed_data()
	print("tables created successfully")
	print("seed data inserted")
	print("one admin login exists")


if __name__ == "__main__":
	main()
	