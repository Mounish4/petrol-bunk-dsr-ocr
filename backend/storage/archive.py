"""Archive & storage module.

Handles: Save Extracted JSON, Store Excel Template, Audit Logs,
History & Search, Download Anytime. Uses local file-based storage.
"""

from __future__ import annotations

import json
import logging
import shutil
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from backend.config import STORAGE_DIR
from backend.models.schemas import DSRRecord, ProcessingStatus

logger = logging.getLogger(__name__)


class ArchiveStorage:
    """File-based storage for DSR records and audit logs."""

    def __init__(self, storage_dir: Path | None = None) -> None:
        self.storage_dir = storage_dir or STORAGE_DIR
        self.records_dir = self.storage_dir / "records"
        self.exports_dir = self.storage_dir / "exports"
        self.audit_dir = self.storage_dir / "audit"
        self.images_dir = self.storage_dir / "images"

        for d in [self.records_dir, self.exports_dir, self.audit_dir, self.images_dir]:
            d.mkdir(parents=True, exist_ok=True)

    def save_record(self, record: DSRRecord) -> str:
        """Save a DSR record to storage."""
        record_path = self.records_dir / f"{record.id}.json"
        data = record.model_dump(mode="json")
        data["processed_at"] = str(data["processed_at"])

        with open(record_path, "w") as f:
            json.dump(data, f, indent=2, default=str)

        # Write audit log
        self._write_audit_log("save", record.id, record.filename)
        logger.info(f"Saved record {record.id}")
        return record.id

    def get_record(self, record_id: str) -> DSRRecord | None:
        """Retrieve a DSR record by ID."""
        record_path = self.records_dir / f"{record_id}.json"
        if not record_path.exists():
            return None

        with open(record_path) as f:
            data = json.load(f)

        return DSRRecord(**data)

    def update_record(self, record: DSRRecord) -> bool:
        """Update an existing record."""
        record_path = self.records_dir / f"{record.id}.json"
        if not record_path.exists():
            return False

        data = record.model_dump(mode="json")
        with open(record_path, "w") as f:
            json.dump(data, f, indent=2, default=str)

        self._write_audit_log("update", record.id, record.filename)
        return True

    def delete_record(self, record_id: str) -> bool:
        """Delete a record."""
        record_path = self.records_dir / f"{record_id}.json"
        if not record_path.exists():
            return False

        record_path.unlink()
        self._write_audit_log("delete", record_id)
        return True

    def list_records(
        self,
        page: int = 1,
        per_page: int = 20,
        search: str | None = None,
        status: ProcessingStatus | None = None,
    ) -> tuple[list[DSRRecord], int]:
        """List records with pagination and optional filtering."""
        all_records: list[DSRRecord] = []

        for record_file in sorted(
            self.records_dir.glob("*.json"), reverse=True
        ):
            try:
                with open(record_file) as f:
                    data = json.load(f)
                record = DSRRecord(**data)

                # Apply filters
                if status and record.status != status:
                    continue
                if search:
                    search_lower = search.lower()
                    searchable = (
                        f"{record.filename} {record.cashier} {record.shift} "
                        f"{record.pump_no}"
                    ).lower()
                    if search_lower not in searchable:
                        continue

                all_records.append(record)
            except Exception as e:
                logger.warning(f"Failed to load record {record_file}: {e}")

        total = len(all_records)
        start = (page - 1) * per_page
        end = start + per_page
        return all_records[start:end], total

    def save_image(self, record_id: str, image_path: str) -> str:
        """Copy uploaded image to archive storage."""
        src = Path(image_path)
        dest = self.images_dir / f"{record_id}{src.suffix}"
        shutil.copy2(str(src), str(dest))
        return str(dest)

    def save_export(self, record_id: str, export_path: str) -> str:
        """Save export file reference."""
        src = Path(export_path)
        dest = self.exports_dir / src.name
        if src != dest:
            shutil.copy2(str(src), str(dest))
        return str(dest)

    def get_audit_log(
        self, record_id: str | None = None, limit: int = 100
    ) -> list[dict[str, Any]]:
        """Get audit log entries."""
        log_path = self.audit_dir / "audit.jsonl"
        if not log_path.exists():
            return []

        entries: list[dict[str, Any]] = []
        with open(log_path) as f:
            for line in f:
                try:
                    entry = json.loads(line.strip())
                    if record_id and entry.get("record_id") != record_id:
                        continue
                    entries.append(entry)
                except json.JSONDecodeError:
                    continue

        return entries[-limit:]

    def _write_audit_log(
        self,
        action: str,
        record_id: str,
        filename: str = "",
    ) -> None:
        """Append to audit log."""
        log_path = self.audit_dir / "audit.jsonl"
        entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "action": action,
            "record_id": record_id,
            "filename": filename,
        }
        with open(log_path, "a") as f:
            f.write(json.dumps(entry) + "\n")
