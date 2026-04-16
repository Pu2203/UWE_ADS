from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base


class Issue(Base):
    __tablename__ = "issue"

    id: Mapped[int] = mapped_column(primary_key=True)
    apartment_unit_id: Mapped[int] = mapped_column(ForeignKey("apartment_unit.id"), nullable=False)
    tenant_id: Mapped[int | None] = mapped_column(ForeignKey("tenant.id"), nullable=True)
    employee_id: Mapped[int | None] = mapped_column(ForeignKey("employee.id"), nullable=True)
    title: Mapped[str] = mapped_column(String(150), nullable=False)
    issue_type: Mapped[str] = mapped_column(
        Enum("MAINTENANCE", "COMPLAINT", name="issue_type_enum"),
        nullable=False,
    )
    description: Mapped[str] = mapped_column(Text, nullable=False)
    priority: Mapped[str] = mapped_column(
        Enum("LOW", "MEDIUM", "HIGH", "CRITICAL", name="issue_priority_enum"),
        nullable=False,
        default="MEDIUM",
    )
    status: Mapped[str] = mapped_column(
        Enum("NEW", "SCHEDULED", "IN_PROGRESS", "RESOLVED", "CLOSED", name="issue_status_enum"),
        nullable=False,
        default="NEW",
    )
    requested_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
