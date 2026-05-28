from __future__ import annotations

import json
from uuid import UUID

import plotly.graph_objects as go
from geoalchemy2.elements import WKTElement
from geoalchemy2.shape import to_shape
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.borehole import Borehole, IngestJob, Project, SPTReading, SoilLayer
from app.schemas.borehole import BoreholeDetail, BoreholeExtracted, BoreholeSummary


def _coords(borehole: Borehole) -> tuple[float | None, float | None]:
    if borehole.location is None:
        return None, None
    point = to_shape(borehole.location)
    return point.y, point.x


def borehole_to_summary(borehole: Borehole) -> BoreholeSummary:
    lat, lon = _coords(borehole)
    return BoreholeSummary(
        id=borehole.id,
        code=borehole.code,
        name=borehole.name,
        latitude=lat,
        longitude=lon,
        elevation_m=borehole.elevation_m,
        total_depth_m=borehole.total_depth_m,
        spt_count=len(borehole.spt_readings),
        layer_count=len(borehole.soil_layers),
    )


def borehole_to_detail(borehole: Borehole) -> BoreholeDetail:
    summary = borehole_to_summary(borehole)
    return BoreholeDetail(
        **summary.model_dump(),
        groundwater_depth_m=borehole.groundwater_depth_m,
        coordinate_system=borehole.coordinate_system,
        raw_location=borehole.raw_location,
        source_filename=borehole.source_filename,
        extraction_confidence=borehole.extraction_confidence,
        soil_layers=borehole.soil_layers,
        spt_readings=borehole.spt_readings,
        created_at=borehole.created_at,
    )


async def get_or_create_project(session: AsyncSession, name: str | None) -> Project | None:
    if not name:
        return None
    result = await session.execute(select(Project).where(Project.name == name))
    project = result.scalar_one_or_none()
    if project:
        return project
    project = Project(name=name)
    session.add(project)
    await session.flush()
    return project


async def save_extracted_borehole(
    session: AsyncSession,
    extracted: BoreholeExtracted,
    source_filename: str,
) -> Borehole:
    project = await get_or_create_project(session, extracted.project_name)

    location = None
    if extracted.latitude is not None and extracted.longitude is not None:
        location = WKTElement(f"POINT({extracted.longitude} {extracted.latitude})", srid=4326)

    borehole = Borehole(
        project_id=project.id if project else None,
        code=extracted.code,
        name=extracted.name,
        location=location,
        elevation_m=extracted.elevation_m,
        groundwater_depth_m=extracted.groundwater_depth_m,
        total_depth_m=extracted.total_depth_m,
        coordinate_system=extracted.coordinate_system,
        raw_location=extracted.raw_location,
        source_filename=source_filename,
        extraction_confidence=extracted.confidence,
        raw_extraction=extracted.model_dump(mode="json"),
    )
    session.add(borehole)
    await session.flush()

    for layer in extracted.soil_layers:
        session.add(
            SoilLayer(
                borehole_id=borehole.id,
                depth_from_m=layer.depth_from_m,
                depth_to_m=layer.depth_to_m,
                description=layer.description,
                uscs_class=layer.uscs_class,
                color=layer.color,
                consistency=layer.consistency,
            )
        )

    for reading in extracted.spt_readings:
        session.add(
            SPTReading(
                borehole_id=borehole.id,
                depth_m=reading.depth_m,
                n_value=reading.n_value,
                blows_1=reading.blows_1,
                blows_2=reading.blows_2,
                blows_3=reading.blows_3,
                recovery_pct=reading.recovery_pct,
                notes=reading.notes,
            )
        )

    await session.flush()
    return borehole


async def list_boreholes(session: AsyncSession, limit: int = 100, offset: int = 0) -> list[BoreholeSummary]:
    result = await session.execute(
        select(Borehole)
        .options(selectinload(Borehole.spt_readings), selectinload(Borehole.soil_layers))
        .order_by(Borehole.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    return [borehole_to_summary(b) for b in result.scalars().all()]


async def get_borehole(session: AsyncSession, borehole_id: UUID) -> Borehole | None:
    result = await session.execute(
        select(Borehole)
        .options(selectinload(Borehole.spt_readings), selectinload(Borehole.soil_layers))
        .where(Borehole.id == borehole_id)
    )
    return result.scalar_one_or_none()


async def search_nearby(
    session: AsyncSession,
    latitude: float,
    longitude: float,
    radius_m: float,
    limit: int,
) -> list[BoreholeSummary]:
    query = text("""
        SELECT b.id
        FROM boreholes b
        WHERE b.location IS NOT NULL
          AND ST_DWithin(
                b.location::geography,
                ST_SetSRID(ST_MakePoint(:lon, :lat), 4326)::geography,
                :radius
              )
        ORDER BY ST_Distance(
            b.location::geography,
            ST_SetSRID(ST_MakePoint(:lon, :lat), 4326)::geography
        )
        LIMIT :limit
    """)
    result = await session.execute(
        query, {"lat": latitude, "lon": longitude, "radius": radius_m, "limit": limit}
    )
    ids = [row[0] for row in result.fetchall()]
    if not ids:
        return []

    boreholes = await session.execute(
        select(Borehole)
        .options(selectinload(Borehole.spt_readings), selectinload(Borehole.soil_layers))
        .where(Borehole.id.in_(ids))
    )
    by_id = {b.id: b for b in boreholes.scalars().all()}
    return [borehole_to_summary(by_id[i]) for i in ids if i in by_id]


def build_spt_profile_figure(borehole: Borehole) -> go.Figure:
    readings = sorted(borehole.spt_readings, key=lambda r: r.depth_m)
    depths = [r.depth_m for r in readings]
    n_values = [r.n_value or 0 for r in readings]

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=n_values,
            y=depths,
            mode="lines+markers",
            name="N-value",
            line=dict(color="#2563eb", width=2),
            marker=dict(size=8),
        )
    )
    fig.update_yaxes(autorange="reversed", title="Depth (m)")
    fig.update_xaxes(title="N-value (SPT)")
    fig.update_layout(
        title=f"SPT Profile — {borehole.code}",
        template="plotly_white",
        height=600,
        margin=dict(l=60, r=40, t=60, b=40),
    )
    return fig


def build_map_geojson(boreholes: list[Borehole]) -> dict:
    features = []
    for b in boreholes:
        lat, lon = _coords(b)
        if lat is None or lon is None:
            continue
        features.append(
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [lon, lat]},
                "properties": {
                    "id": str(b.id),
                    "code": b.code,
                    "name": b.name,
                    "elevation_m": b.elevation_m,
                    "total_depth_m": b.total_depth_m,
                    "spt_count": len(b.spt_readings),
                },
            }
        )
    return {"type": "FeatureCollection", "features": features}


def spt_profile_json(borehole: Borehole) -> dict:
    fig = build_spt_profile_figure(borehole)
    return json.loads(fig.to_json())
