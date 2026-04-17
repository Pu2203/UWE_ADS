from __future__ import annotations

from datetime import date
from decimal import Decimal

from sqlalchemy import CheckConstraint, Date, Enum, ForeignKey, Numeric
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base


class LeaseAgreement(Base):
    __tablename__ = "lease_agreement"
    __table_args__ = (
        CheckConstraint("end_date > start_date", name="chk_lease_dates"),
        CheckConstraint("monthly_rent >= 0", name="chk_lease_monthly_rent"),
        CheckConstraint("deposit_required >= 0", name="chk_lease_deposit_required"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    tenant_id: Mapped[int] = mapped_column(ForeignKey("tenant.id"), nullable=False)
    apartment_unit_id: Mapped[int] = mapped_column(ForeignKey("apartment_unit.id"), nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    monthly_rent: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    deposit_required: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, default=Decimal("0.00"))
    status: Mapped[str] = mapped_column(
        Enum("PENDING", "ACTIVE", "ENDED", "TERMINATED", name="lease_status_enum"),
        nullable=False,
        default="PENDING",
    )
