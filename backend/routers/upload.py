"""Upload router - handles DSR image/PDF uploads."""

from __future__ import annotations

import logging
import uuid
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile

from backend.config import UPLOAD_DIR
from backend.models.schemas import ProcessingStatus, UploadResponse

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/upload", tags=["upload"])

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".pdf", ".bmp", ".tiff", ".tif"}


@router.post("/", response_model=UploadResponse)
async def upload_dsr(file: UploadFile = File(...)) -> UploadResponse:
    """Upload a DSR image or PDF for processing."""
    if not file.filename:
        raise HTTPException(status_code=400, detail="No filename provided")

    ext = Path(file.filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type: {ext}. "
            f"Allowed: {', '.join(ALLOWED_EXTENSIONS)}",
        )

    file_id = str(uuid.uuid4())
    safe_filename = f"{file_id}{ext}"
    file_path = UPLOAD_DIR / safe_filename

    try:
        content = await file.read()
        with open(file_path, "wb") as f:
            f.write(content)

        logger.info(f"Uploaded: {file.filename} -> {safe_filename}")
        return UploadResponse(
            id=file_id,
            filename=file.filename,
            status=ProcessingStatus.PENDING,
            message=f"File uploaded successfully. Use /api/process/{file_id} to start processing.",
        )
    except Exception as e:
        logger.error(f"Upload failed: {e}")
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")


@router.post("/batch", response_model=list[UploadResponse])
async def upload_batch(files: list[UploadFile] = File(...)) -> list[UploadResponse]:
    """Upload multiple DSR files."""
    responses: list[UploadResponse] = []
    for file in files:
        try:
            response = await upload_dsr(file)
            responses.append(response)
        except HTTPException as e:
            responses.append(
                UploadResponse(
                    id="",
                    filename=file.filename or "unknown",
                    status=ProcessingStatus.FAILED,
                    message=str(e.detail),
                )
            )
    return responses
