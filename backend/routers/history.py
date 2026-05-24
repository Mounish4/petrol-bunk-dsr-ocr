"""History router - handles record listing, search, and audit logs."""

from __future__ import annotations

import logging
from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from backend.models.schemas import DSRRecord, HistoryResponse, ProcessingStatus
from backend.storage.archive import ArchiveStorage

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/history", tags=["history"])

storage = ArchiveStorage()


@router.get("/", response_model=HistoryResponse)
async def list_records(
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=20, ge=1, le=100),
    search: Optional[str] = Query(default=None),
    status: Optional[str] = Query(default=None),
) -> HistoryResponse:
    """List processed DSR records with pagination and search."""
    status_filter = None
    if status:
        try:
            status_filter = ProcessingStatus(status)
        except ValueError:
            raise HTTPException(
                status_code=400, detail=f"Invalid status: {status}"
            )

    records, total = storage.list_records(
        page=page, per_page=per_page, search=search, status=status_filter
    )

    return HistoryResponse(
        records=records,
        total=total,
        page=page,
        per_page=per_page,
    )


@router.get("/{record_id}", response_model=DSRRecord)
async def get_record(record_id: str) -> DSRRecord:
    """Get a specific DSR record."""
    record = storage.get_record(record_id)
    if not record:
        raise HTTPException(
            status_code=404, detail=f"Record not found: {record_id}"
        )
    return record


@router.delete("/{record_id}")
async def delete_record(record_id: str) -> dict[str, str]:
    """Delete a DSR record."""
    if storage.delete_record(record_id):
        return {"message": f"Record {record_id} deleted"}
    raise HTTPException(
        status_code=404, detail=f"Record not found: {record_id}"
    )


@router.get("/{record_id}/audit")
async def get_audit_log(
    record_id: str,
    limit: int = Query(default=50, ge=1, le=500),
) -> list[dict]:
    """Get audit log for a specific record."""
    return storage.get_audit_log(record_id=record_id, limit=limit)


@router.get("/audit/all")
async def get_all_audit_logs(
    limit: int = Query(default=100, ge=1, le=1000),
) -> list[dict]:
    """Get all audit log entries."""
    return storage.get_audit_log(limit=limit)
