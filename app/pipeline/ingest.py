from __future__ import annotations

import json
from pathlib import Path
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.borehole import IngestJob
from app.services.borehole_service import save_extracted_borehole
from app.services.extractor import extract_borehole_data
from app.services.ocr import enrich_with_ocr
from app.services.pdf_reader import read_pdf


async def run_ingest(session: AsyncSession, job_id: UUID, pdf_path: Path, filename: str) -> None:
    job = await session.get(IngestJob, job_id)
    if not job:
        return

    job.status = "processing"
    await session.commit()

    try:
        document = read_pdf(str(pdf_path), filename)
        if document.needs_ocr:
            document = enrich_with_ocr(str(pdf_path), document)

        extracted = await extract_borehole_data(document.full_text, filename)
        borehole = await save_extracted_borehole(session, extracted, filename)

        job.status = "completed"
        job.borehole_id = borehole.id
        await session.commit()
    except Exception as exc:
        await session.rollback()
        job = await session.get(IngestJob, job_id)
        if job:
            job.status = "failed"
            job.error_message = str(exc)[:2000]
            await session.commit()
        raise
