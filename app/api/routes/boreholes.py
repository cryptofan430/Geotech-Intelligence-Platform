from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.borehole import Project
from app.schemas.borehole import (
    BoreholeDetail,
    BoreholeSummary,
    GeoSearchRequest,
    ProjectCreate,
    ProjectResponse,
)
from app.services.borehole_service import (
    borehole_to_detail,
    get_borehole,
    list_boreholes,
    search_nearby,
)

router = APIRouter(prefix="/boreholes", tags=["boreholes"])


@router.get("", response_model=list[BoreholeSummary])
async def get_boreholes(
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
) -> list[BoreholeSummary]:
    return await list_boreholes(db, limit=limit, offset=offset)


@router.get("/{borehole_id}", response_model=BoreholeDetail)
async def get_borehole_detail(borehole_id: UUID, db: AsyncSession = Depends(get_db)) -> BoreholeDetail:
    borehole = await get_borehole(db, borehole_id)
    if not borehole:
        raise HTTPException(status_code=404, detail="Borehole not found")
    return borehole_to_detail(borehole)


@router.post("/search/nearby", response_model=list[BoreholeSummary])
async def geo_search(request: GeoSearchRequest, db: AsyncSession = Depends(get_db)) -> list[BoreholeSummary]:
    return await search_nearby(
        db,
        latitude=request.latitude,
        longitude=request.longitude,
        radius_m=request.radius_m,
        limit=request.limit,
    )


projects_router = APIRouter(prefix="/projects", tags=["projects"])


@projects_router.post("", response_model=ProjectResponse)
async def create_project(payload: ProjectCreate, db: AsyncSession = Depends(get_db)) -> Project:
    project = Project(name=payload.name, client=payload.client, description=payload.description)
    db.add(project)
    await db.commit()
    await db.refresh(project)
    return project
