"""Excel export module using OpenPyXL.

Auto-fills the DSR Excel template with extracted data.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from backend.config import EXPORT_DIR, TEMPLATE_DIR
from backend.models.schemas import DSRRecord

logger = logging.getLogger(__name__)

# Cell mapping: DSR field -> Excel cell reference
TEMPLATE_CELL_MAP: dict[str, str] = {
    "opening_reading": "B3",
    "closing_reading": "B4",
    "total_qty": "B5",
    "rate": "B6",
    "amount": "B7",
    "cashier": "E3",
    "cash_paid.amount": "E4",
    "cash_paid.total": "E5",
    "expenditure": "E6",
    "lubes": "D10",
    "closing_cash": "D11",
    "shortage": "D12",
    "balance_cash": "D13",
    "testing_amount": "D8",
    "testing_litres": "D9",
    "card_and_upi.total": "D14",
    "indent.total": "D15",
}

TOTALS_CELL_MAP: dict[str, str] = {
    "total_sales_amount": "B17",
    "testing_amount": "B18",
    "paytm_upi": "B19",
    "card_amount": "B20",
    "cash_collected": "B21",
    "expenditure": "B22",
    "indent": "B23",
    "shortage": "B24",
}


class ExcelExporter:
    """Export DSR records to Excel files."""

    def __init__(self) -> None:
        self.template_path = TEMPLATE_DIR / "dsr_template.xlsx"
        self._ensure_template()

    def _ensure_template(self) -> None:
        """Create default DSR template if it doesn't exist."""
        if self.template_path.exists():
            return

        wb = Workbook()
        ws = wb.active
        ws.title = "DSR Report"

        # Styling
        header_font = Font(bold=True, size=12, color="FFFFFF")
        header_fill = PatternFill(
            start_color="1F4E79", end_color="1F4E79", fill_type="solid"
        )
        label_font = Font(bold=True, size=10)
        value_font = Font(size=10)
        thin_border = Border(
            left=Side(style="thin"),
            right=Side(style="thin"),
            top=Side(style="thin"),
            bottom=Side(style="thin"),
        )

        # Title
        ws.merge_cells("A1:F1")
        ws["A1"] = "DAILY SALES REPORT (DSR)"
        ws["A1"].font = Font(bold=True, size=14, color="FFFFFF")
        ws["A1"].fill = PatternFill(
            start_color="003366", end_color="003366", fill_type="solid"
        )
        ws["A1"].alignment = Alignment(horizontal="center")

        # Date/Shift row
        ws.merge_cells("A2:C2")
        ws["A2"] = "Date:"
        ws["A2"].font = label_font
        ws.merge_cells("D2:F2")
        ws["D2"] = "Shift:"
        ws["D2"].font = label_font

        # MS Section
        labels_left = [
            ("A3", "Opening Reading"),
            ("A4", "Closing Reading"),
            ("A5", "Total Qty"),
            ("A6", "Rate"),
            ("A7", "Amount"),
        ]

        for cell, label in labels_left:
            ws[cell] = label
            ws[cell].font = label_font
            ws[cell].border = thin_border

        # Values column B
        for row in range(3, 8):
            ws[f"B{row}"].border = thin_border
            ws[f"B{row}"].number_format = "#,##0.00"

        # Right side labels
        labels_right = [
            ("D3", "Collected By"),
            ("D4", "Amount"),
            ("D5", "Total"),
            ("D6", "Expenditure"),
        ]

        for cell, label in labels_right:
            ws[cell] = label
            ws[cell].font = label_font
            ws[cell].border = thin_border

        for row in range(3, 7):
            ws[f"E{row}"].border = thin_border

        # Totals section
        ws.merge_cells("A9:F9")
        ws["A9"] = "TOTALS"
        ws["A9"].font = header_font
        ws["A9"].fill = header_fill
        ws["A9"].alignment = Alignment(horizontal="center")

        totals_labels = [
            ("A10", "Total Sales Amount"),
            ("A11", "Testing Amount"),
            ("A12", "Paytm / UPI"),
            ("A13", "Card Amount"),
            ("A14", "Cash Collected"),
            ("A15", "Expenditure"),
            ("A16", "Indent"),
            ("A17", "Shortage"),
            ("A18", "Balance Cash"),
            ("A19", "Closing Cash"),
        ]

        for cell, label in totals_labels:
            ws[cell] = label
            ws[cell].font = label_font
            ws[cell].border = thin_border

        for row in range(10, 20):
            ws[f"B{row}"].border = thin_border
            ws[f"B{row}"].number_format = "#,##0.00"

        # Column widths
        ws.column_dimensions["A"].width = 22
        ws.column_dimensions["B"].width = 18
        ws.column_dimensions["C"].width = 5
        ws.column_dimensions["D"].width = 18
        ws.column_dimensions["E"].width = 18
        ws.column_dimensions["F"].width = 15

        wb.save(str(self.template_path))
        logger.info(f"Created DSR template: {self.template_path}")

    def export(
        self,
        record: DSRRecord,
        output_filename: str | None = None,
    ) -> Path:
        """Export a single DSR record to Excel."""
        wb = load_workbook(str(self.template_path))
        ws = wb.active

        # Fill in data
        self._fill_record(ws, record)

        # Save
        if output_filename is None:
            output_filename = f"dsr_{record.id}.xlsx"
        output_path = EXPORT_DIR / output_filename
        wb.save(str(output_path))
        logger.info(f"Exported DSR to: {output_path}")
        return output_path

    def export_multiple(
        self,
        records: list[DSRRecord],
        output_filename: str | None = None,
    ) -> Path:
        """Export multiple DSR records to a single Excel file."""
        wb = Workbook()
        wb.remove(wb.active)

        for i, record in enumerate(records):
            ws = wb.create_sheet(title=f"DSR_{i + 1}")
            self._create_sheet_layout(ws)
            self._fill_record(ws, record)

        if output_filename is None:
            output_filename = "dsr_batch_export.xlsx"
        output_path = EXPORT_DIR / output_filename
        wb.save(str(output_path))
        logger.info(f"Exported {len(records)} DSR records to: {output_path}")
        return output_path

    def _fill_record(self, ws: Any, record: DSRRecord) -> None:
        """Fill worksheet with DSR record data."""
        data_map = {
            "B3": record.opening_reading,
            "B4": record.closing_reading,
            "B5": record.total_qty,
            "B6": record.rate,
            "B7": record.amount,
            "E3": record.cashier,
            "E4": record.cash_paid.amount if record.cash_paid else 0,
            "E5": record.cash_paid.total if record.cash_paid else 0,
            "E6": record.expenditure,
            "B10": record.amount,
            "B11": record.testing_amount,
            "B12": record.card_and_upi.total if record.card_and_upi else 0,
            "B13": 0,  # Card amount
            "B14": record.cash_paid.total if record.cash_paid else 0,
            "B15": record.expenditure,
            "B16": record.indent.total if record.indent else 0,
            "B17": record.shortage,
            "B18": record.balance_cash,
            "B19": record.closing_cash,
        }

        for cell, value in data_map.items():
            ws[cell] = value

        # Add shift and date info
        if record.shift:
            ws["D2"] = f"Shift: {record.shift}"
        ws["A2"] = f"Date: {record.processed_at.strftime('%Y-%m-%d')}"

    def _create_sheet_layout(self, ws: Any) -> None:
        """Create DSR layout in a worksheet."""
        label_font = Font(bold=True, size=10)
        thin_border = Border(
            left=Side(style="thin"),
            right=Side(style="thin"),
            top=Side(style="thin"),
            bottom=Side(style="thin"),
        )

        ws.merge_cells("A1:F1")
        ws["A1"] = "DAILY SALES REPORT (DSR)"
        ws["A1"].font = Font(bold=True, size=14)
        ws["A1"].alignment = Alignment(horizontal="center")

        labels = [
            ("A3", "Opening Reading"),
            ("A4", "Closing Reading"),
            ("A5", "Total Qty"),
            ("A6", "Rate"),
            ("A7", "Amount"),
            ("A10", "Total Sales Amount"),
            ("A11", "Testing Amount"),
            ("A12", "Paytm / UPI"),
            ("A13", "Card Amount"),
            ("A14", "Cash Collected"),
            ("A15", "Expenditure"),
            ("A16", "Indent"),
            ("A17", "Shortage"),
            ("A18", "Balance Cash"),
            ("A19", "Closing Cash"),
        ]

        for cell, label in labels:
            ws[cell] = label
            ws[cell].font = label_font
            ws[cell].border = thin_border
