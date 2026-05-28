from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class SPTReadingSchema(BaseModel):
    model_config = {"from_attributes": True}

    depth_m: float
    n_value: int | None = None
    blows_1: int | None = None
    blows_2: int | None = None
    blows_3: int | None = None
    recovery_pct: float | None = None
    notes: str | None = None


class SoilLayerSchema(BaseModel):
    model_config = {"from_attributes": True}

    depth_from_m: float
    depth_to_m: float
    description: str | None = None
    uscs_class: str | None = None
    color: str | None = None
    consistency: str | None = None


class BoreholeExtracted(BaseModel):
    """Structured output expected from LLM extraction."""

    code: str = Field(description="Borehole identifier, e.g. BH-01, SPT-03")
    name: str | None = None
    latitude: float | None = Field(None, description="WGS84 latitude in decimal degrees")
    longitude: float | None = Field(None, description="WGS84 longitude in decimal degrees")
    raw_location: str | None = Field(None, description="Original location text from report")
    coordinate_system: str | None = None
    elevation_m: float | None = None
    groundwater_depth_m: float | None = None
    total_depth_m: float | None = None
    project_name: str | None = None
    soil_layers: list[SoilLayerSchema] = Field(default_factory=list)
    spt_readings: list[SPTReadingSchema] = Field(default_factory=list)
    confidence: float = Field(0.0, ge=0.0, le=1.0)
    notes: str | None = None


class BoreholeSummary(BaseModel):
    id: UUID
    code: str
    name: str | None
    latitude: float | None = None
    longitude: float | None = None
    elevation_m: float | None
    total_depth_m: float | None
    spt_count: int = 0
    layer_count: int = 0

    model_config = {"from_attributes": True}


class BoreholeDetail(BoreholeSummary):
    model_config = {"from_attributes": True}

    groundwater_depth_m: float | None
    coordinate_system: str | None
    raw_location: str | None
    source_filename: str | None
    extraction_confidence: float | None
    soil_layers: list[SoilLayerSchema]
    spt_readings: list[SPTReadingSchema]
    created_at: datetime


class GeoSearchRequest(BaseModel):
    latitude: float
    longitude: float
    radius_m: float = Field(5000, gt=0, le=100_000)
    limit: int = Field(50, ge=1, le=200)


class IngestJobResponse(BaseModel):
    id: UUID
    filename: str
    status: str
    borehole_id: UUID | None = None
    error_message: str | None = None

    model_config = {"from_attributes": True}


class ProjectCreate(BaseModel):
    name: str
    client: str | None = None
    description: str | None = None


class ProjectResponse(BaseModel):
    id: UUID
    name: str
    client: str | None
    description: str | None

    model_config = {"from_attributes": True}
