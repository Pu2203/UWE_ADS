from __future__ import annotations
from datetime import date
from sqlalchemy import Date, String
from sqlalchemy.orm import Mapped, mapped_column
from src.models.base import Base


class ReportRecord(Base):
    __tablename__ = "report_record"
    __table_args__ = {"extend_existing": True}

    id: Mapped[int] = mapped_column(primary_key=True)
    report_type: Mapped[str] = mapped_column(String(100), nullable=False)
    generated_date: Mapped[date] = mapped_column(Date, nullable=False)
