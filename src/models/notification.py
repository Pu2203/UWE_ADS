from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, Enum, JSON, String, func
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base


class Notification(Base):
	__tablename__ = "notification"

	notification_id: Mapped[int] = mapped_column(primary_key=True)
	channel: Mapped[str] = mapped_column(
		Enum("EMAIL", "SMS", "LETTER", "IN_APP", name="notification_channel_enum"),
		nullable=False,
	)
	template_code: Mapped[str] = mapped_column(String(80), nullable=False)
	payload_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
	sent_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
	delivery_status: Mapped[str] = mapped_column(
		Enum("PENDING", "SENT", "FAILED", name="notification_delivery_status_enum"),
		nullable=False,
		default="PENDING",
	)
	created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False)
