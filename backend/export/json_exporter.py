"""JSON export module."""

from __future__ import annotations

import json
import logging
from pathlib import Path

from backend.config import EXPORT_DIR
from backend.models.schemas import DSRRecord

logger = logging.getLogger(__name__)


class JSONExporter:
    """Export DSR records to JSON files."""

    def export(
        self,
        record: DSRRecord,
        output_filename: str | None = None,
        pretty: bool = True,
    ) -> Path:
        """Export a single DSR record to JSON."""
        if output_filename is None:
            output_filename = f"dsr_{record.id}.json"

        output_path = EXPORT_DIR / output_filename
        data = record.model_dump(mode="json")

        with open(output_path, "w") as f:
            json.dump(data, f, indent=2 if pretty else None, default=str)

        logger.info(f"Exported DSR to JSON: {output_path}")
        return output_path

    def export_multiple(
        self,
        records: list[DSRRecord],
        output_filename: str | None = None,
        pretty: bool = True,
    ) -> Path:
        """Export multiple DSR records to a single JSON file."""
        if output_filename is None:
            output_filename = "dsr_batch_export.json"

        output_path = EXPORT_DIR / output_filename
        data = [r.model_dump(mode="json") for r in records]

        with open(output_path, "w") as f:
            json.dump(data, f, indent=2 if pretty else None, default=str)

        logger.info(f"Exported {len(records)} records to JSON: {output_path}")
        return output_path
