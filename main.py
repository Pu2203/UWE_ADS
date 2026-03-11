from __future__ import annotations

import logging
import sys

from PySide6.QtWidgets import QApplication, QMessageBox

from src.core.config import load_config
from src.core.logger import setup_logging
from src.database.connection import check_connection, create_db_engine
from src.views.main_window import MainWindow


def run() -> int:
	config = load_config()
	setup_logging(config.log_file_path)
	logger = logging.getLogger(__name__)

	logger.info("Starting %s v%s", config.app_name, config.app_version)

	engine = create_db_engine(config.database_url)
	connected, message = check_connection(engine)
	if connected:
		logger.info(message)
	else:
		logger.error(message)

	app = QApplication(sys.argv)

	if not connected:
		QMessageBox.critical(None, "Database Error", message)
		return 1

	window = MainWindow(title=config.app_name)
	window.show()

	return app.exec()


if __name__ == "__main__":
	raise SystemExit(run())
