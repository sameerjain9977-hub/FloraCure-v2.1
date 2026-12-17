import uuid
from datetime import datetime, timezone
from typing import List, Optional
from sqlalchemy import String, Integer, Text, Boolean, DateTime, ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from backend.app.models.base import Base, GUID, TimestampMixin


class GardenPlant(Base, TimestampMixin):
    """Represents an individual plant or plant container in a user's personal garden."""
    __tablename__ = "garden_plants"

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
    herb_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("herbs.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    nickname: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    quantity: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    location: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)  # e.g. Balcony, Kitchen, Garden Bed
    date_planted: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    image_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    thumbnail_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="garden_plants")
    herb: Mapped["Herb"] = relationship("Herb", back_populates="garden_instances")
    care_logs: Mapped[List["PlantCareLog"]] = relationship(
        "PlantCareLog",
        back_populates="plant",
        cascade="all, delete-orphan",
        order_by="desc(PlantCareLog.activity_date)",
    )
    care_schedules: Mapped[List["PlantCareSchedule"]] = relationship(
        "PlantCareSchedule",
        back_populates="plant",
        cascade="all, delete-orphan",
        order_by="asc(PlantCareSchedule.next_due_date)",
    )

    __table_args__ = (
        Index("ix_garden_plants_user_herb", "user_id", "herb_id"),
        Index("ix_garden_plants_user_created", "user_id", "created_at"),
    )


class PlantCareLog(Base, TimestampMixin):
    """Log entry recording a specific care activity performed on a garden plant."""
    __tablename__ = "plant_care_logs"

    id: Mapped[str] = mapped_column(
        GUID,
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )
    plant_id: Mapped[str] = mapped_column(
        GUID,
        ForeignKey("garden_plants.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id: Mapped[str] = mapped_column(
        GUID,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    activity_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        index=True,
    )  # watering, fertilizing, pruning, repotting, other
    activity_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
        index=True,
    )
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Relationships
    plant: Mapped["GardenPlant"] = relationship("GardenPlant", back_populates="care_logs")
    user: Mapped["User"] = relationship("User")

    __table_args__ = (
        Index("ix_care_logs_plant_date", "plant_id", "activity_date"),
        Index("ix_care_logs_user_date", "user_id", "activity_date"),
    )


class PlantCareSchedule(Base, TimestampMixin):
    """Care schedule and reminder configuration for a garden plant."""
    __tablename__ = "plant_care_schedules"

    id: Mapped[str] = mapped_column(
        GUID,
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )
    plant_id: Mapped[str] = mapped_column(
        GUID,
        ForeignKey("garden_plants.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id: Mapped[str] = mapped_column(
        GUID,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    activity_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )  # watering, fertilizing, pruning, repotting, other
    frequency_days: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
    )  # e.g., 3, 7, 14, 30; if None, one-time task
    next_due_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        index=True,
    )
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
    last_completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    # Relationships
    plant: Mapped["GardenPlant"] = relationship("GardenPlant", back_populates="care_schedules")
    user: Mapped["User"] = relationship("User")

    __table_args__ = (
        Index("ix_care_schedules_user_active_due", "user_id", "is_active", "next_due_date"),
    )
