import uuid
from datetime import datetime

from geoalchemy2 import Geometry
from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Project(Base):
    __tablename__ = "projects"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    client: Mapped[str | None] = mapped_column(String(255))
    description: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    boreholes: Mapped[list["Borehole"]] = relationship(back_populates="project")


class Borehole(Base):
    __tablename__ = "boreholes"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("projects.id"), nullable=True)
    code: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    name: Mapped[str | None] = mapped_column(String(255))
    location = mapped_column(Geometry("POINT", srid=4326), nullable=True)
    elevation_m: Mapped[float | None] = mapped_column(Float)
    groundwater_depth_m: Mapped[float | None] = mapped_column(Float)
    total_depth_m: Mapped[float | None] = mapped_column(Float)
    coordinate_system: Mapped[str | None] = mapped_column(String(64))
    raw_location: Mapped[str | None] = mapped_column(String(255))
    source_filename: Mapped[str | None] = mapped_column(String(512))
    extraction_confidence: Mapped[float | None] = mapped_column(Float)
    raw_extraction: Mapped[dict | None] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    project: Mapped[Project | None] = relationship(back_populates="boreholes")
    soil_layers: Mapped[list["SoilLayer"]] = relationship(
        back_populates="borehole", cascade="all, delete-orphan", order_by="SoilLayer.depth_from_m"
    )
    spt_readings: Mapped[list["SPTReading"]] = relationship(
        back_populates="borehole", cascade="all, delete-orphan", order_by="SPTReading.depth_m"
    )


class SoilLayer(Base):
    __tablename__ = "soil_layers"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    borehole_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("boreholes.id", ondelete="CASCADE"))
    depth_from_m: Mapped[float] = mapped_column(Float, nullable=False)
    depth_to_m: Mapped[float] = mapped_column(Float, nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    uscs_class: Mapped[str | None] = mapped_column(String(16))
    color: Mapped[str | None] = mapped_column(String(64))
    consistency: Mapped[str | None] = mapped_column(String(64))

    borehole: Mapped[Borehole] = relationship(back_populates="soil_layers")


class SPTReading(Base):
    __tablename__ = "spt_readings"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    borehole_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("boreholes.id", ondelete="CASCADE"))
    depth_m: Mapped[float] = mapped_column(Float, nullable=False)
    n_value: Mapped[int | None] = mapped_column(Integer)
    blows_1: Mapped[int | None] = mapped_column(Integer)
    blows_2: Mapped[int | None] = mapped_column(Integer)
    blows_3: Mapped[int | None] = mapped_column(Integer)
    recovery_pct: Mapped[float | None] = mapped_column(Float)
    notes: Mapped[str | None] = mapped_column(Text)

    borehole: Mapped[Borehole] = relationship(back_populates="spt_readings")


class IngestJob(Base):
    __tablename__ = "ingest_jobs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    filename: Mapped[str] = mapped_column(String(512), nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="pending")
    error_message: Mapped[str | None] = mapped_column(Text)
    borehole_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("boreholes.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
