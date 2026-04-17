from __future__ import annotations

from decimal import Decimal

from sqlalchemy import CheckConstraint, Enum, ForeignKey, Numeric, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base


class ApartmentUnit(Base):
    __tablename__ = "apartment"
    __table_args__ = (
        UniqueConstraint("building_id", "apartment_number", name="uq_apartment_number"),
        CheckConstraint("bedrooms >= 0", name="chk_apartment_bedrooms"),
        CheckConstraint("bathrooms >= 0", name="chk_apartment_bathrooms"),
        CheckConstraint("max_tenants > 0", name="chk_apartment_max_tenants"),
        CheckConstraint("monthly_rent >= 0", name="chk_apartment_monthly_rent"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    building_id: Mapped[int] = mapped_column(ForeignKey("building.id"), nullable=False)
    apartment_type_id: Mapped[int] = mapped_column(ForeignKey("apartment_type.id"), nullable=False)
    apartment_number: Mapped[str] = mapped_column(String(20), nullable=False)
    bedrooms: Mapped[int] = mapped_column(nullable=False, default=0)
    bathrooms: Mapped[int] = mapped_column(nullable=False, default=0)
    floor: Mapped[int | None] = mapped_column(nullable=True)
    furnishing_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    parking_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    council_tax_band: Mapped[str | None] = mapped_column(String(10), nullable=True)
    square_feet: Mapped[Decimal | None] = mapped_column(Numeric(10, 2), nullable=True)
    max_tenants: Mapped[int] = mapped_column(nullable=False, default=1)
    monthly_rent: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    occupancy_status: Mapped[str] = mapped_column(
        Enum("AVAILABLE", "OCCUPIED", "MAINTENANCE", "INACTIVE", name="apartment_status_enum"),
        nullable=False,
        default="AVAILABLE",
    )
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
