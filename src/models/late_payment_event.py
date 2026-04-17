from __future__ import annotations

from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, Enum, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base


class LatePaymentEvent(Base):
    __tablename__ = "late_payment_event"
    __table_args__ = (
        CheckConstraint("days_overdue >= 0", name="chk_late_payment_days"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    invoice_id: Mapped[int] = mapped_column(ForeignKey("invoice.id", ondelete="CASCADE"), nullable=False)
    detected_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False)
    days_overdue: Mapped[int] = mapped_column(nullable=False)
    status: Mapped[str] = mapped_column(
        Enum("OPEN", "NOTIFIED", "RESOLVED", name="late_payment_event_status_enum"),
        nullable=False,
        default="OPEN",
    )
