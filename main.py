from __future__ import annotations

import logging
import sys

from PySide6.QtWidgets import QApplication, QMessageBox

from src.core.config import load_config
from src.core.logger import setup_logging
from src.controllers.login_controller import LoginController
from src.database.connection import check_connection, create_db_engine
from src.database.init_db import init_db
from src.database.init_db import seed_data
from src.services.auth_service import AuthService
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
    
    init_db()
    seed_data()
    
    auth_service = AuthService()
    login_controller = LoginController(auth_service=auth_service)
    authenticated_user = login_controller.run_login(app_name=config.app_name)
    if authenticated_user is None:
        logger.info("Authentication cancelled or failed")
        return 0
    
    window = MainWindow(title=config.app_name, user=authenticated_user, auth_service=auth_service)
    window.show()
    
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(run())
