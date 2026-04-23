# Author: Sadhman - 24060963
from src.database.session_manager import get_session
from src.core.session_state import session_state
from sqlalchemy import text
import logging

logger = logging.getLogger(__name__)


def write_audit_log(
    *,
    session: object,
    account_id: int,
    office_id: int | None,
    action_type: str,
    entity_type: str,
    entity_id: int | None,
    description: str | None = None,
    status: str | None = None,
) -> None:
    """Write an audit log row using the provided active database session."""
    try:
        session.execute(
            text(
                "INSERT INTO audit_log ("
                "account_id, office_id, action_type, entity_type, entity_id, description, status"
                ") VALUES ("
                ":account_id, :office_id, :action_type, :entity_type, :entity_id, :description, :status"
                ")"
            ),
            {
                "account_id": int(account_id),
                "office_id": int(office_id) if office_id is not None else None,
                "action_type": action_type,
                "entity_type": entity_type,
                "entity_id": int(entity_id) if entity_id is not None else None,
                "description": description,
                "status": status,
            },
        )
    except Exception as e:
        logger.error(f"Failed to create audit log: {e}")


class AuditService:
    @staticmethod
    def log_action(action: str, entity_type: str, entity_id: int | None, details: str = ""):
        """Logs a user action into the database for auditing purposes."""
        try:
            current_user = session_state.get_current_user()
            # If no user is logged in, default to account 1 (System Admin) for safety
            account_id = current_user.id if current_user else 1
            office_id = current_user.office_id if current_user else None

            with get_session() as session:
                write_audit_log(
                    session=session,
                    account_id=int(account_id),
                    office_id=int(office_id) if office_id is not None else None,
                    action_type=action,
                    entity_type=entity_type,
                    entity_id=int(entity_id) if entity_id is not None else None,
                    description=details,
                    status=None,
                )
        except Exception as e:
            logger.error(f"Failed to create audit log: {e}")
