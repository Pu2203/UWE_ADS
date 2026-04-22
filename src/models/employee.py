from __future__ import annotations
from datetime import date, datetime
from sqlalchemy import Date, DateTime, Enum, ForeignKey, LargeBinary, String, func
from sqlalchemy.orm import Mapped, mapped_column
from src.models.base import Base


class Employee(Base):
    __tablename__ = "employee"

    id: Mapped[int] = mapped_column(primary_key=True)
    office_id: Mapped[int] = mapped_column(
        ForeignKey("office.id"), nullable=False
    )
    employee_code: Mapped[str] = mapped_column(String(30), nullable=False, unique=True)
    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    last_name: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(150), nullable=False, unique=True)
    phone: Mapped[str | None] = mapped_column(String(30), nullable=True)
    ni_cipher: Mapped[bytes | None] = mapped_column(LargeBinary(255), nullable=True)
    ni_hash: Mapped[bytes | None] = mapped_column(LargeBinary(32), nullable=True)
    employment_status: Mapped[str] = mapped_column(
        Enum("ACTIVE", "SUSPENDED", "LEFT", name="employment_status_enum"),
        nullable=False,
        default="ACTIVE",
    )
    dob: Mapped[date | None] = mapped_column(Date, nullable=True)
    hired_at: Mapped[date] = mapped_column(Date, nullable=False)
    occupation: Mapped[str | None] = mapped_column(String(100), nullable=True)
    job_title: Mapped[str | None] = mapped_column(String(100), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now(), nullable=False
    )