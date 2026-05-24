"""CSV export module."""

from __future__ import annotations

import csv
import logging
from io import StringIO
from pathlib import Path

from backend.config import EXPORT_DIR
from backend.models.schemas import DSRRecord

logger = logging.getLogger(__name__)

CSV_COLUMNS = [
    "id",
    "filename",
    "processed_at",
    "shift",
    "pump_no",
    "cashier",
    "ms",
    "opening_reading",
    "closing_reading",
    "total_qty",
    "rate",
    "amount",
    "testing_litres",
    "testing_amount",
    "cash_paid_amount",
    "expenditure",
    "lubes",
    "closing_cash",
    "shortage",
    "balance_cash",
    "card_upi_total",
    "indent_total",
]


class CSVExporter:
    """Export DSR records to CSV files."""

    def export(
        self,
        record: DSRRecord,
        output_filename: str | None = None,
    ) -> Path:
        """Export a single DSR record to CSV."""
        return self.export_multiple(
            [record],
            output_filename or f"dsr_{record.id}.csv",
        )

    def export_multiple(
        self,
        records: list[DSRRecord],
        output_filename: str | None = None,
    ) -> Path:
        """Export multiple DSR records to a single CSV file."""
        if output_filename is None:
            output_filename = "dsr_batch_export.csv"

        output_path = EXPORT_DIR / output_filename

        with open(output_path, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS)
            writer.writeheader()

            for record in records:
                row = self._record_to_row(record)
                writer.writerow(row)

        logger.info(f"Exported {len(records)} records to CSV: {output_path}")
        return output_path

    def to_string(self, records: list[DSRRecord]) -> str:
        """Export records to CSV string."""
        output = StringIO()
        writer = csv.DictWriter(output, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        for record in records:
            writer.writerow(self._record_to_row(record))
        return output.getvalue()

    @staticmethod
    def _record_to_row(record: DSRRecord) -> dict[str, str | float]:
        return {
            "id": record.id,
            "filename": record.filename,
            "processed_at": str(record.processed_at),
            "shift": record.shift,
            "pump_no": record.pump_no,
            "cashier": record.cashier,
            "ms": record.ms,
            "opening_reading": record.opening_reading,
            "closing_reading": record.closing_reading,
            "total_qty": record.total_qty,
            "rate": record.rate,
            "amount": record.amount,
            "testing_litres": record.testing_litres,
            "testing_amount": record.testing_amount,
            "cash_paid_amount": record.cash_paid.total if record.cash_paid else 0,
            "expenditure": record.expenditure,
            "lubes": record.lubes,
            "closing_cash": record.closing_cash,
            "shortage": record.shortage,
            "balance_cash": record.balance_cash,
            "card_upi_total": record.card_and_upi.total if record.card_and_upi else 0,
            "indent_total": record.indent.total if record.indent else 0,
        }
