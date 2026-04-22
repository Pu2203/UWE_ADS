from __future__ import annotations
from datetime import date, datetime
from decimal import Decimal
from sqlalchemy import Date, DateTime, Enum, ForeignKey, Integer, Numeric, func
from sqlalchemy.orm import Mapped, mapped_column
from src.models.base import Base


class LeaseChangeRequest(Base):
    __tablename__ = "early_termination_request"
    __table_args__ = {"extend_existing": True}

    id: Mapped[int] = mapped_column(primary_key=True)
    lease_id: Mapped[int] = mapped_column(ForeignKey("lease_agreement.id", ondelete="CASCADE"), nullable=False)
    tenant_id: Mapped[int] = mapped_column(ForeignKey("tenant.id"), nullable=False)
    approved_by_employee_id: Mapped[int | None] = mapped_column(ForeignKey("employee.id"), nullable=True)
    request_date: Mapped[date] = mapped_column(Date, nullable=False)
    proposed_move_out_date: Mapped[date] = mapped_column(Date, nullable=False)
    notice_months_required: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    penalty_rate: Mapped[Decimal] = mapped_column(Numeric(5, 4), nullable=False, default=Decimal("0.0500"))
    status: Mapped[str] = mapped_column(
        Enum("REQUESTED", "APPROVED", "REJECTED", "CANCELLED",
             name="termination_status_enum"),
        nullable=False, default="REQUESTED",
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False)
