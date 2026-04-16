from __future__ import annotations

from sqlalchemy import ForeignKey, PrimaryKeyConstraint
from sqlalchemy.dialects.mysql import BIGINT
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base


class NotificationIssue(Base):
    __tablename__ = "notification_issue"
    __table_args__ = (
        PrimaryKeyConstraint("notification_id", "issue_id"),
    )

    notification_id: Mapped[int] = mapped_column(
        ForeignKey("notification.notification_id", ondelete="CASCADE"),
        nullable=False,
    )
    issue_id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True),
        ForeignKey("issue.id", ondelete="CASCADE"),
        nullable=False,
    )
