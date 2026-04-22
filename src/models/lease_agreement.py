from __future__ import annotations
from datetime import date, datetime
from decimal import Decimal
from sqlalchemy import Boolean, Date, DateTime, Enum, ForeignKey, Integer, Numeric, func
from sqlalchemy.orm import Mapped, mapped_column
from src.models.base import Base


class LeaseAgreement(Base):
    __tablename__ = "lease_agreement"

    id: Mapped[int] = mapped_column(primary_key=True)
    tenant_id: Mapped[int] = mapped_column(ForeignKey("tenant.id"), nullable=False)
    apartment_id: Mapped[int] = mapped_column(ForeignKey("apartment.id"), nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    available_from: Mapped[date | None] = mapped_column(Date, nullable=True)
    monthly_rent: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    deposit_amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, default=0)
    minimum_tenancy_months: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    bills_included: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    lease_status: Mapped[str] = mapped_column(
        Enum("PENDING", "ACTIVE", "ENDED", "TERMINATED", name="lease_status_enum"),
        nullable=False, default="PENDING",
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False)
