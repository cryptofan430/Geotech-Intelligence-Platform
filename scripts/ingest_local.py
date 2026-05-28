"""CLI helper: ingest a local PDF without starting the API."""

from __future__ import annotations

import argparse
import asyncio
from pathlib import Path
from uuid import uuid4

from app.database import async_session
from app.models.borehole import IngestJob
from app.pipeline.ingest import run_ingest


async def main(pdf_path: Path) -> None:
    if not pdf_path.exists():
        raise SystemExit(f"File not found: {pdf_path}")

    async with async_session() as session:
        job = IngestJob(id=uuid4(), filename=pdf_path.name, status="pending")
        session.add(job)
        await session.commit()

        await run_ingest(session, job.id, pdf_path, pdf_path.name)
        await session.refresh(job)

        if job.status == "completed":
            print(f"OK — borehole_id={job.borehole_id}")
        else:
            print(f"FAILED — {job.error_message}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Ingest a borehole PDF")
    parser.add_argument("pdf", type=Path, help="Path to SPT borehole PDF")
    args = parser.parse_args()
    asyncio.run(main(args.pdf))
