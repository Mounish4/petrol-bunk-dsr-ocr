"""Export router - handles DSR data export in multiple formats."""

from __future__ import annotations

import logging
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from backend.export.csv_exporter import CSVExporter
from backend.export.excel_exporter import ExcelExporter
from backend.export.json_exporter import JSONExporter
from backend.models.schemas import ExportFormat, ExportRequest
from backend.storage.archive import ArchiveStorage

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/export", tags=["export"])

storage = ArchiveStorage()
excel_exporter = ExcelExporter()
json_exporter = JSONExporter()
csv_exporter = CSVExporter()


@router.post("/")
async def export_records(request: ExportRequest) -> FileResponse:
    """Export DSR records in the specified format."""
    records = []
    for record_id in request.record_ids:
        record = storage.get_record(record_id)
        if record:
            records.append(record)

    if not records:
        raise HTTPException(status_code=404, detail="No records found")

    try:
        if request.format == ExportFormat.EXCEL:
            if len(records) == 1:
                output_path = excel_exporter.export(records[0])
            else:
                output_path = excel_exporter.export_multiple(records)
            media_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

        elif request.format == ExportFormat.JSON:
            if len(records) == 1:
                output_path = json_exporter.export(records[0])
            else:
                output_path = json_exporter.export_multiple(records)
            media_type = "application/json"

        elif request.format == ExportFormat.CSV:
            if len(records) == 1:
                output_path = csv_exporter.export(records[0])
            else:
                output_path = csv_exporter.export_multiple(records)
            media_type = "text/csv"

        else:
            raise HTTPException(status_code=400, detail=f"Unknown format: {request.format}")

        # Archive the export
        for record in records:
            storage.save_export(record.id, str(output_path))

        return FileResponse(
            path=str(output_path),
            filename=output_path.name,
            media_type=media_type,
        )

    except Exception as e:
        logger.error(f"Export failed: {e}")
        raise HTTPException(status_code=500, detail=f"Export failed: {str(e)}")


@router.get("/{record_id}/{format}")
async def export_single(record_id: str, format: str) -> FileResponse:
    """Quick export a single record."""
    try:
        export_format = ExportFormat(format.lower())
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid format: {format}. Use: excel, json, csv",
        )

    request = ExportRequest(record_ids=[record_id], format=export_format)
    return await export_records(request)
