from __future__ import annotations

from datetime import date

from sqlalchemy import Date, Enum, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base


class RightToRentCheck(Base):
    __tablename__ = "right_to_rent_check"

    id: Mapped[int] = mapped_column(primary_key=True)
    employee_id: Mapped[int] = mapped_column(ForeignKey("employee.id"), nullable=False)
    tenant_id: Mapped[int] = mapped_column(ForeignKey("tenant.id"), nullable=False)
    check_date: Mapped[date] = mapped_column(Date, nullable=False)
    method: Mapped[str] = mapped_column(
        Enum("MANUAL", "ONLINE", "DVS", name="right_to_rent_method_enum"),
        nullable=False,
    )
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    result: Mapped[str] = mapped_column(
        Enum("PASS", "FAIL", "FOLLOW_UP_REQUIRED", name="right_to_rent_result_enum"),
        nullable=False,
    )
    retention_end_date: Mapped[date | None] = mapped_column(Date, nullable=True)
