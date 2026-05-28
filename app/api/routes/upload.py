from pathlib import Path
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import async_session, get_db
from app.models.borehole import IngestJob
from app.pipeline.ingest import run_ingest
from app.schemas.borehole import IngestJobResponse

router = APIRouter(prefix="/upload", tags=["upload"])


@router.post("/pdf", response_model=IngestJobResponse)
async def upload_pdf(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
) -> IngestJob:
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported")

    content = await file.read()
    max_bytes = settings.max_upload_mb * 1024 * 1024
    if len(content) > max_bytes:
        raise HTTPException(status_code=413, detail=f"File exceeds {settings.max_upload_mb} MB limit")

    upload_dir = Path(settings.upload_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)

    job = IngestJob(filename=file.filename, status="pending")
    db.add(job)
    await db.flush()

    dest = upload_dir / f"{job.id}_{file.filename}"
    dest.write_bytes(content)

    async def _process(job_id: UUID, path: Path, name: str) -> None:
        async with async_session() as session:
            await run_ingest(session, job_id, path, name)

    background_tasks.add_task(_process, job.id, dest, file.filename)
    await db.commit()
    await db.refresh(job)
    return job


@router.get("/jobs/{job_id}", response_model=IngestJobResponse)
async def get_job(job_id: UUID, db: AsyncSession = Depends(get_db)) -> IngestJob:
    job = await db.get(IngestJob, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job
