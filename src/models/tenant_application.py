from __future__ import annotations

from datetime import date, datetime, time

from sqlalchemy import Date, DateTime, Enum, ForeignKey, String, Text, Time, func
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base


class TenantApplication(Base):
    __tablename__ = "tenant_application"

    id: Mapped[int] = mapped_column(primary_key=True)
    office_id: Mapped[int] = mapped_column(ForeignKey("office.id"), nullable=False)
    apartment_type_id: Mapped[int] = mapped_column(ForeignKey("apartment_type.id"), nullable=False)
    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    email: Mapped[str] = mapped_column(String(150), nullable=False)
    phone_no: Mapped[str | None] = mapped_column(String(30), nullable=True)
    preferred_time: Mapped[time | None] = mapped_column(Time, nullable=True)
    preferred_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    message: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(
        Enum("SUBMITTED", "APPROVED", "REJECTED", "WITHDRAWN", name="tenant_application_status_enum"),
        nullable=False,
        default="SUBMITTED",
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False)
