from __future__ import annotations

from datetime import date
from decimal import Decimal

from sqlalchemy import CheckConstraint, Date, Enum, ForeignKey, Numeric
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base


class Deposit(Base):
    __tablename__ = "deposit"
    __table_args__ = (
        CheckConstraint("amount >= 0", name="chk_deposit_amount"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    lease_id: Mapped[int] = mapped_column(ForeignKey("lease_agreement.id", ondelete="CASCADE"), nullable=False)
    received_date: Mapped[date] = mapped_column(Date, nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    status: Mapped[str] = mapped_column(
        Enum("RECEIVED", "PROTECTED", "RETURNED", "DISPUTED", name="deposit_status_enum"),
        nullable=False,
        default="RECEIVED",
    )
