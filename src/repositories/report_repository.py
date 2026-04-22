# Author: Sadman - 24060963
from sqlalchemy import text
from src.database.session_manager import get_session
import logging

logger = logging.getLogger(__name__)

class ReportRepository:
    """
    Handles database operations for pulling system reports.
    """
    
    @staticmethod
    def get_occupancy_report():
        try:
            with get_session() as session:
                result = session.execute(text("SELECT * FROM vw_apartment_occupancy")).mappings().all()
                return[dict(row) for row in result]
        except Exception as e:
            logger.error(f"Error fetching occupancy report: {e}")
            return[]

    @staticmethod
    def get_financial_report():
        try:
            with get_session() as session:
                result = session.execute(text("SELECT * FROM vw_financial_report")).mappings().all()
                return [dict(row) for row in result]
        except Exception as e:
            logger.error(f"Error fetching financial report: {e}")
            return[]

    @staticmethod
    def get_maintenance_report():
        try:
            with get_session() as session:
                result = session.execute(text("SELECT * FROM vw_maintenance_report")).mappings().all()
                return [dict(row) for row in result]
        except Exception as e:
            logger.error(f"Error fetching maintenance report: {e}")
            return[]