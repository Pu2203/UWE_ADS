from __future__ import annotations

from datetime import date
from decimal import Decimal

from sqlalchemy import CheckConstraint, Date, Enum, ForeignKey, Numeric
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base


class EarlyTerminationRequest(Base):
    __tablename__ = "early_termination_request"
    __table_args__ = (
        CheckConstraint("notice_months_required >= 0", name="chk_early_termination_notice"),
        CheckConstraint("penalty_rate >= 0 AND penalty_rate <= 1", name="chk_early_termination_penalty"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    lease_id: Mapped[int] = mapped_column(ForeignKey("lease_agreement.id", ondelete="CASCADE"), nullable=False)
    tenant_id: Mapped[int] = mapped_column(ForeignKey("tenant.id"), nullable=False)
    approved_by_employee_id: Mapped[int | None] = mapped_column(ForeignKey("employee.id"), nullable=True)
    request_date: Mapped[date] = mapped_column(Date, nullable=False)
    proposed_move_out_date: Mapped[date] = mapped_column(Date, nullable=False)
    notice_months_required: Mapped[int] = mapped_column(nullable=False, default=1)
    penalty_rate: Mapped[Decimal] = mapped_column(Numeric(5, 4), nullable=False, default=Decimal("0.0500"))
    status: Mapped[str] = mapped_column(
        Enum("REQUESTED", "APPROVED", "REJECTED", "CANCELLED", name="early_termination_status_enum"),
        nullable=False,
        default="REQUESTED",
    )
