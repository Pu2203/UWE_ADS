from __future__ import annotations

from decimal import Decimal

from sqlalchemy import CheckConstraint, Enum, ForeignKey, Numeric, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base


class ApartmentUnit(Base):
    __tablename__ = "apartment_unit"
    __table_args__ = (
        UniqueConstraint("building_id", "unit_number", name="uq_apartment_unit"),
        CheckConstraint("rooms > 0", name="chk_apartment_rooms"),
        CheckConstraint("monthly_rent >= 0", name="chk_apartment_rent"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    building_id: Mapped[int] = mapped_column(ForeignKey("building.id"), nullable=False)
    unit_type_id: Mapped[int] = mapped_column(ForeignKey("unit_type.id"), nullable=False)
    unit_number: Mapped[str] = mapped_column(String(20), nullable=False)
    floor: Mapped[int | None] = mapped_column(nullable=True)
    rooms: Mapped[int] = mapped_column(nullable=False)
    square_feet: Mapped[Decimal | None] = mapped_column(Numeric(10, 2), nullable=True)
    monthly_rent: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    status: Mapped[str] = mapped_column(
        Enum("AVAILABLE", "OCCUPIED", "MAINTENANCE", "INACTIVE", name="apartment_status_enum"),
        nullable=False,
        default="AVAILABLE",
    )
