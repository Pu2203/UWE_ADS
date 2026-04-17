from __future__ import annotations

from sqlalchemy import ForeignKey, LargeBinary, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base


class RightToRentEvidence(Base):
    __tablename__ = "right_to_rent_evidence"
    __table_args__ = (
        UniqueConstraint("right_to_rent_check_id", "attachment_id", name="uq_right_to_rent_evidence"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    right_to_rent_check_id: Mapped[int] = mapped_column(ForeignKey("right_to_rent_check.id", ondelete="CASCADE"), nullable=False)
    attachment_id: Mapped[int] = mapped_column(ForeignKey("attachment.id", ondelete="CASCADE"), nullable=False)
    immutable_hash: Mapped[bytes | None] = mapped_column(LargeBinary(32), nullable=True)
