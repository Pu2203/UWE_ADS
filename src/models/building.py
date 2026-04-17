from __future__ import annotations

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base


class Building(Base):
    __tablename__ = "building"

    id: Mapped[int] = mapped_column(primary_key=True)
    office_id: Mapped[int] = mapped_column(ForeignKey("office.id"), nullable=False)
    address_id: Mapped[int] = mapped_column(ForeignKey("address.id"), nullable=False)
    building_name: Mapped[str] = mapped_column(String(150), nullable=False)
