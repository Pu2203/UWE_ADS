from __future__ import annotations

from sqlalchemy import ForeignKey, PrimaryKeyConstraint
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base


class LeaseAttachment(Base):
    __tablename__ = "lease_attachment"
    __table_args__ = (
        PrimaryKeyConstraint("lease_id", "attachment_id"),
    )

    lease_id: Mapped[int] = mapped_column(ForeignKey("lease_agreement.id", ondelete="CASCADE"), nullable=False)
    attachment_id: Mapped[int] = mapped_column(ForeignKey("attachment.id", ondelete="CASCADE"), nullable=False)
