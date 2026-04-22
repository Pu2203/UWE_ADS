from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base


class WorkOrder(Base):
    __tablename__ = "work_order"

    id: Mapped[int] = mapped_column(primary_key=True)
    maintenance_request_id: Mapped[int] = mapped_column(
        ForeignKey("maintenance_request.id", ondelete="CASCADE"),
        nullable=False,
    )
    assigned_to_employee_id: Mapped[int] = mapped_column(ForeignKey("employee.id"), nullable=False)
    scheduled_start: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    scheduled_end: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    status: Mapped[str] = mapped_column(
        Enum("NEW", "ASSIGNED", "IN_PROGRESS", "DONE", "CANCELLED", name="work_order_status_enum"),
        nullable=False,
        default="NEW",
    )
