from __future__ import annotations

from sqlalchemy import ForeignKey, PrimaryKeyConstraint
from sqlalchemy.dialects.mysql import BIGINT
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base


class NotificationRecipient(Base):
    __tablename__ = "notification_recipient"
    __table_args__ = (
        PrimaryKeyConstraint("notification_id", "tenant_id"),
    )

    notification_id: Mapped[int] = mapped_column(
        ForeignKey("notification.notification_id", ondelete="CASCADE"),
        nullable=False,
    )
    tenant_id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True),
        ForeignKey("tenant.id", ondelete="CASCADE"),
        nullable=False,
    )
