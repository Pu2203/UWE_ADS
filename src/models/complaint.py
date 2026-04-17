"""Complaint model matching the complaint table in schema.sql.
Author: Aceline - 24019399
"""
from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import Date, DateTime, Enum, ForeignKey, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base


class Complaint(Base):
    __tablename__ = "complaint"

    id: Mapped[int] = mapped_column(primary_key=True)
    tenant_id: Mapped[int] = mapped_column(
        ForeignKey("tenant.id"), nullable=False
    )
    apartment_id: Mapped[int | None] = mapped_column(
        ForeignKey("apartment.id"), nullable=True
    )
    handled_by_employee_id: Mapped[int | None] = mapped_column(
        ForeignKey("employee.id"), nullable=True
    )
    description: Mapped[str] = mapped_column(Text, nullable=False)
    date_submitted: Mapped[date] = mapped_column(Date, nullable=False)
    complaint_status: Mapped[str] = mapped_column(
        Enum("OPEN", "IN_PROGRESS", "RESOLVED", "CLOSED",
             name="complaint_status_enum"),
        nullable=False,
        default="OPEN",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False
    )
    closed_at: Mapped[datetime | None] = mapped_column(
        DateTime, nullable=True
    )