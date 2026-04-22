from __future__ import annotations
from datetime import datetime
from sqlalchemy import DateTime, Enum, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column
from src.models.base import Base


class Tenant(Base):
    __tablename__ = "tenant"

    id: Mapped[int] = mapped_column(primary_key=True)
    created_by_employee_id: Mapped[int] = mapped_column(
        ForeignKey("employee.id"), nullable=False
    )
    status: Mapped[str] = mapped_column(
        Enum("ACTIVE", "INACTIVE", "BLACKLISTED", name="tenant_status_enum"),
        nullable=False,
        default="ACTIVE",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False
    )