import uuid
from datetime import datetime, timezone
from typing import Optional, Any
from sqlalchemy import String, Float, DateTime, ForeignKey, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from backend.app.models.base import Base, GUID


class IdentificationHistory(Base):
    __tablename__ = "identification_history"

    id: Mapped[str] = mapped_column(
        GUID,
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )
    user_id: Mapped[str] = mapped_column(
        GUID,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    herb_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("herbs.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    predicted_label: Mapped[str] = mapped_column(String(100), nullable=False)
    scientific_name: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    top_predictions: Mapped[Any] = mapped_column(JSON, nullable=False)
    image_path: Mapped[str] = mapped_column(String(500), nullable=False)
    thumbnail_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
        index=True,
    )

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="identification_scans")
    herb: Mapped[Optional["Herb"]] = relationship("Herb", back_populates="identification_scans")
