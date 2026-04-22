from __future__ import annotations
from datetime import date, datetime
from decimal import Decimal
from sqlalchemy import Date, DateTime, Enum, ForeignKey, Numeric, Text, func
from sqlalchemy.orm import Mapped, mapped_column
from src.models.base import Base


class MaintenanceRequest(Base):
    __tablename__ = "maintenance_request"

    id: Mapped[int] = mapped_column(primary_key=True)
    apartment_id: Mapped[int] = mapped_column(ForeignKey("apartment.id"), nullable=False)
    tenant_id: Mapped[int | None] = mapped_column(ForeignKey("tenant.id"), nullable=True)
    reported_by_employee_id: Mapped[int | None] = mapped_column(ForeignKey("employee.id"), nullable=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    priority: Mapped[str] = mapped_column(
        Enum("LOW", "MEDIUM", "HIGH", "CRITICAL", name="priority_enum"),
        nullable=False, default="MEDIUM",
    )
    request_status: Mapped[str] = mapped_column(
        Enum("NEW", "SCHEDULED", "IN_PROGRESS", "RESOLVED", "CLOSED",
             name="maintenance_status_enum"),
        nullable=False, default="NEW",
    )
    date_reported: Mapped[date] = mapped_column(Date, nullable=False)
    scheduled_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    resolved_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    resolved_cost: Mapped[Decimal | None] = mapped_column(Numeric(10, 2), nullable=True)
    time_taken_hours: Mapped[Decimal | None] = mapped_column(Numeric(10, 2), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False)
