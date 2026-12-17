import uuid
from datetime import datetime, timezone
from typing import List, Optional
from sqlalchemy import String, Integer, Text, Boolean, DateTime, ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from backend.app.models.base import Base, GUID, TimestampMixin


class Herb(Base, TimestampMixin):
    __tablename__ = "herbs"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
    )
    common_name: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        index=True,
        nullable=False,
    )
    scientific_name: Mapped[Optional[str]] = mapped_column(
        String(150),
        index=True,
        nullable=True,
    )
    family: Mapped[Optional[str]] = mapped_column(
        String(100),
        index=True,
        nullable=True,
    )
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    traditional_uses: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    preparation_methods: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    safety_precautions: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    contraindications: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    gbif_taxon_key: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    inaturalist_taxon_id: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    dimpsar_class_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        unique=True,
        nullable=True,
    )
    dataset_label: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    synonyms: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    verification_status: Mapped[str] = mapped_column(
        String(50),
        default="canonical_dimpsar",
        nullable=False,
    )
    dataset_sources: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    attribution: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_model_supported: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Relationships
    images: Mapped[List["HerbImage"]] = relationship(
        "HerbImage",
        back_populates="herb",
        cascade="all, delete-orphan",
    )
    identification_scans: Mapped[List["IdentificationHistory"]] = relationship(
        "IdentificationHistory",
        back_populates="herb",
    )
    garden_instances: Mapped[List["GardenPlant"]] = relationship(
        "GardenPlant",
        back_populates="herb",
    )


class HerbImage(Base):
    __tablename__ = "herb_images"

    id: Mapped[str] = mapped_column(
        GUID,
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )
    herb_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("herbs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    file_path: Mapped[str] = mapped_column(String(500), nullable=False)
    caption: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    attribution: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    license: Mapped[str] = mapped_column(String(50), default="CC BY 4.0")
    is_primary: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    herb: Mapped["Herb"] = relationship("Herb", back_populates="images")
