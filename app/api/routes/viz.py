from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.services.borehole_service import build_map_geojson, get_borehole, spt_profile_json

router = APIRouter(prefix="/viz", tags=["visualization"])


@router.get("/boreholes/{borehole_id}/spt-profile")
async def spt_profile(borehole_id: UUID, db: AsyncSession = Depends(get_db)) -> JSONResponse:
    borehole = await get_borehole(db, borehole_id)
    if not borehole:
        raise HTTPException(status_code=404, detail="Borehole not found")
    if not borehole.spt_readings:
        raise HTTPException(status_code=404, detail="No SPT readings for this borehole")
    return JSONResponse(spt_profile_json(borehole))


@router.get("/map")
async def map_points(db: AsyncSession = Depends(get_db)) -> dict:
    from sqlalchemy import select
    from sqlalchemy.orm import selectinload

    from app.models.borehole import Borehole

    result = await db.execute(
        select(Borehole)
        .options(selectinload(Borehole.spt_readings))
        .where(Borehole.location.isnot(None))
        .limit(500)
    )
    boreholes = result.scalars().all()
    return build_map_geojson(boreholes)
