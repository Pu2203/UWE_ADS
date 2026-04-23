# Author: Sadhman - 24060963
from src.database.session_manager import get_session
from src.core.session_state import session_state
from sqlalchemy import text
import logging

logger = logging.getLogger(__name__)

class AuditService:
    @staticmethod
    def log_action(action: str, entity_type: str, entity_id: int, details: str = ""):
        """Logs a user action into the database for auditing purposes."""
        try:
            current_user = session_state.get_current_user()
            # If no user is logged in, default to account 1 (System Admin) for safety
            account_id = current_user.id if current_user else 1

            with get_session() as session:
                sql = text("""
                    INSERT INTO audit_log (account_id, action_type, entity_type, entity_id, description)
                    VALUES (:account_id, :action, :entity_type, :entity_id, :details)
                """)
                session.execute(sql, {
                    "account_id": account_id,
                    "action": action,
                    "entity_type": entity_type,
                    "entity_id": entity_id,
                    "details": details
                })
                session.commit()
        except Exception as e:
            logger.error(f"Failed to create audit log: {e}")