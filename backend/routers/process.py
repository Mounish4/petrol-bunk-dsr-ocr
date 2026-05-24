"""Process router - handles DSR OCR pipeline execution."""

from __future__ import annotations

import logging
from pathlib import Path

from fastapi import APIRouter, HTTPException, Query

from backend.config import UPLOAD_DIR, USE_GPU
from backend.models.schemas import (
    DSRRecord,
    ProcessingStatus,
    ProcessResponse,
    ReviewRequest,
)
from backend.pipeline.pipeline import DSRPipeline
from backend.storage.archive import ArchiveStorage

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/process", tags=["process"])

pipeline = DSRPipeline(use_gpu=USE_GPU)
storage = ArchiveStorage()


@router.post("/{file_id}", response_model=ProcessResponse)
async def process_dsr(
    file_id: str,
    use_trocr: bool = Query(default=True, description="Use TrOCR for handwritten text"),
) -> ProcessResponse:
    """Process an uploaded DSR image through the OCR pipeline."""
    # Find uploaded file
    uploaded_file = _find_uploaded_file(file_id)
    if not uploaded_file:
        raise HTTPException(status_code=404, detail=f"File not found: {file_id}")

    logger.info(f"Processing file: {uploaded_file}")

    try:
        # Run pipeline
        if uploaded_file.suffix.lower() == ".pdf":
            records = pipeline.process_pdf(str(uploaded_file), use_trocr=use_trocr)
            if records:
                record = records[0]  # Return first page for now
            else:
                raise ValueError("No pages found in PDF")
        else:
            record = pipeline.process_image(str(uploaded_file), use_trocr=use_trocr)

        # Save to storage
        storage.save_record(record)
        storage.save_image(record.id, str(uploaded_file))

        return ProcessResponse(
            record=record,
            message="DSR processed successfully" if record.status == ProcessingStatus.COMPLETED
            else f"Processing completed with status: {record.status}",
        )

    except Exception as e:
        logger.error(f"Processing failed: {e}")
        raise HTTPException(status_code=500, detail=f"Processing failed: {str(e)}")


@router.get("/{record_id}/status", response_model=DSRRecord)
async def get_status(record_id: str) -> DSRRecord:
    """Get processing status and results for a record."""
    record = storage.get_record(record_id)
    if not record:
        raise HTTPException(status_code=404, detail=f"Record not found: {record_id}")
    return record


@router.post("/review", response_model=DSRRecord)
async def review_record(request: ReviewRequest) -> DSRRecord:
    """Review and correct a processed DSR record."""
    record = storage.get_record(request.record_id)
    if not record:
        raise HTTPException(
            status_code=404, detail=f"Record not found: {request.record_id}"
        )

    # Apply corrections
    for field_name, new_value in request.corrections.items():
        if hasattr(record, field_name):
            setattr(record, field_name, new_value)

    if request.approved:
        record.status = ProcessingStatus.REVIEWED

    storage.update_record(record)
    return record


def _find_uploaded_file(file_id: str) -> Path | None:
    """Find an uploaded file by ID."""
    for f in UPLOAD_DIR.iterdir():
        if f.stem == file_id:
            return f
    return None
