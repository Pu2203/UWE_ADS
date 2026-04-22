from __future__ import annotations
from datetime import datetime
from decimal import Decimal
from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, Integer, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column
from src.models.base import Base


class Apartment(Base):
    __tablename__ = "apartment"

    id: Mapped[int] = mapped_column(primary_key=True)
    building_id: Mapped[int] = mapped_column(ForeignKey("building.id"), nullable=False)
    apartment_number: Mapped[str] = mapped_column(String(20), nullable=False)
    apartment_type_id: Mapped[int] = mapped_column(ForeignKey("apartment_type.id"), nullable=False)
    bedrooms: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    bathrooms: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    floor: Mapped[int | None] = mapped_column(Integer, nullable=True)
    furnishing_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    parking_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    council_tax_band: Mapped[str | None] = mapped_column(String(10), nullable=True)
    square_feet: Mapped[Decimal | None] = mapped_column(Numeric(10, 2), nullable=True)
    max_tenants: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    is_student_only: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    occupancy_status: Mapped[str] = mapped_column(
        Enum("AVAILABLE", "OCCUPIED", "MAINTENANCE", "INACTIVE", name="occupancy_status_enum"),
        nullable=False, default="AVAILABLE",
    )
    monthly_rent: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now(), nullable=False
    )