from __future__ import annotations

from sqlalchemy import ForeignKey, PrimaryKeyConstraint
from sqlalchemy.dialects.mysql import BIGINT
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base


class NotificationInvoice(Base):
    __tablename__ = "notification_invoice"
    __table_args__ = (
        PrimaryKeyConstraint("notification_id", "invoice_id"),
    )

    notification_id: Mapped[int] = mapped_column(
        ForeignKey("notification.notification_id", ondelete="CASCADE"),
        nullable=False,
    )
    invoice_id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True),
        ForeignKey("invoice.id", ondelete="CASCADE"),
        nullable=False,
    )
