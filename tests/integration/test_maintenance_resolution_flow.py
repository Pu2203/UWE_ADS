# Author: Sadhman - 24060963
import pytest
from src.database.session_manager import get_session
from sqlalchemy import text

def test_maintenance_report_integration():
    """Ensures the view correctly reads data from the database tables."""
    with get_session() as session:
        result = session.execute(text("SELECT * FROM vw_maintenance_report")).mappings().all()
        assert isinstance(result, list)