"""Notification service — create and query in-app notifications.

This is the notification API referenced in the README cross-cutting column.
It is called by M3 (maintenance scheduling) and M4 (late-payment detection).

Author: Onel - 23036364
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import text
from sqlalchemy.orm import Session

from src.database.session_manager import get_session


@dataclass
class NotificationRecord:
    id: int
    notification_type: str
    message: str
    created_at: datetime


class NotificationService:
    """Create, read, and mark-read in-app notifications."""

    # ── Creation (used by other services) ───────────────

    @staticmethod
    def send_notification(
        notification_type: str,
        message: str,
        recipient_account_ids: list[int],
        invoice_id: int | None = None,
        maintenance_request_id: int | None = None,
        session: Session | None = None,
    ) -> int:
        """Create a notification and link it to recipients (and optionally an invoice or maintenance request).

        If an external *session* is supplied the caller owns the transaction;
        otherwise a new session is opened and committed here.
        """

        def _do(s: Session) -> int:
            s.execute(
                text(
                    "INSERT INTO notification (notification_type, message) "
                    "VALUES (:ntype, :msg)"
                ),
                {"ntype": notification_type, "msg": message},
            )
            notif_id = int(
                s.execute(text("SELECT LAST_INSERT_ID() AS id")).scalar_one()
            )

            for account_id in recipient_account_ids:
                s.execute(
                    text(
                        "INSERT INTO notification_recipient "
                        "(notification_id, account_id, is_read) "
                        "VALUES (:nid, :aid, FALSE)"
                    ),
                    {"nid": notif_id, "aid": account_id},
                )

            if invoice_id is not None:
                s.execute(
                    text(
                        "INSERT INTO notification_invoice "
                        "(notification_id, invoice_id) "
                        "VALUES (:nid, :iid)"
                    ),
                    {"nid": notif_id, "iid": invoice_id},
                )

            if maintenance_request_id is not None:
                s.execute(
                    text(
                        "INSERT INTO notification_maintenance_request "
                        "(notification_id, maintenance_request_id) "
                        "VALUES (:nid, :mid)"
                    ),
                    {"nid": notif_id, "mid": maintenance_request_id},
                )

            return notif_id

        if session is not None:
            return _do(session)

        with get_session() as s:
            return _do(s)

    # ── Queries ─────────────────────────────────────────

    @staticmethod
    def get_notifications_for_account(
        account_id: int,
        unread_only: bool = False,
    ) -> list[NotificationRecord]:
        with get_session() as session:
            query = (
                "SELECT n.id, n.notification_type, n.message, n.created_at "
                "FROM notification n "
                "JOIN notification_recipient nr ON nr.notification_id = n.id "
                "WHERE nr.account_id = :aid "
            )
            params: dict[str, object] = {"aid": account_id}
            if unread_only:
                query += "AND nr.is_read = FALSE "
            query += "ORDER BY n.created_at DESC"

            rows = session.execute(text(query), params).all()
            return [
                NotificationRecord(
                    id=int(r.id),
                    notification_type=str(r.notification_type),
                    message=str(r.message),
                    created_at=r.created_at,
                )
                for r in rows
            ]

    @staticmethod
    def mark_as_read(notification_id: int, account_id: int) -> None:
        with get_session() as session:
            session.execute(
                text(
                    "UPDATE notification_recipient "
                    "SET is_read = TRUE, read_at = NOW() "
                    "WHERE notification_id = :nid AND account_id = :aid"
                ),
                {"nid": notification_id, "aid": account_id},
            )

    @staticmethod
    def get_unread_count(account_id: int) -> int:
        with get_session() as session:
            result = session.execute(
                text(
                    "SELECT COUNT(*) FROM notification_recipient "
                    "WHERE account_id = :aid AND is_read = FALSE"
                ),
                {"aid": account_id},
            ).scalar_one()
            return int(result)