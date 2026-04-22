from __future__ import annotations
from datetime import date, datetime
from decimal import Decimal
from sqlalchemy import Date, DateTime, Enum, ForeignKey, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column
from src.models.base import Base


class Payment(Base):
    __tablename__ = "payment"

    id: Mapped[int] = mapped_column(primary_key=True)
    invoice_id: Mapped[int] = mapped_column(ForeignKey("invoice.id", ondelete="CASCADE"), nullable=False)
    recorded_by_employee_id: Mapped[int | None] = mapped_column(ForeignKey("employee.id"), nullable=True)
    payment_date: Mapped[date] = mapped_column(Date, nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    payment_method: Mapped[str] = mapped_column(
        Enum("CASH", "BANK_TRANSFER", "CARD", "OTHER", name="payment_method_enum"),
        nullable=False,
    )
    payment_status: Mapped[str] = mapped_column(
        Enum("PENDING", "SUCCESS", "FAILED", "REFUNDED", name="payment_status_enum"),
        nullable=False, default="SUCCESS",
    )
    reference_no: Mapped[str | None] = mapped_column(String(100), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False)
