"""Pydantic models for the DSR OCR pipeline."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


class ProcessingStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    REVIEWED = "reviewed"


class DSRField(BaseModel):
    label: str
    value: str
    confidence: float = Field(ge=0.0, le=1.0)
    source: str = "paddleocr"  # paddleocr | trocr | combined


class CashPaid(BaseModel):
    collected_by: str = ""
    amount: float = 0.0
    total: float = 0.0


class CardAndUPI(BaseModel):
    total: float = 0.0


class Indent(BaseModel):
    total: float = 0.0


class Totals(BaseModel):
    total_sales_amount: float = 0.0
    testing_amount: float = 0.0
    paytm_upi: float = 0.0
    card_amount: float = 0.0
    cash_collected: float = 0.0
    expenditure: float = 0.0
    indent: float = 0.0
    shortage: float = 0.0


class DSRRecord(BaseModel):
    """Structured DSR data extracted from the image."""
    id: str = ""
    filename: str = ""
    processed_at: datetime = Field(default_factory=datetime.utcnow)
    status: ProcessingStatus = ProcessingStatus.PENDING

    # Core DSR fields
    shift: str = ""
    pump_no: str = ""
    cashier: str = ""
    ms: str = ""
    opening_reading: float = 0.0
    closing_reading: float = 0.0
    total_qty: float = 0.0
    rate: float = 0.0
    amount: float = 0.0

    # HSD (High Speed Diesel) fields
    hsd: Optional[dict[str, Any]] = None

    # Testing
    testing_litres: float = 0.0
    testing_amount: float = 0.0

    # Card & UPI
    card_and_upi: CardAndUPI = Field(default_factory=CardAndUPI)

    # Indent
    indent: Indent = Field(default_factory=Indent)

    # Cash
    cash_paid: CashPaid = Field(default_factory=CashPaid)

    # Other fields
    expenditure: float = 0.0
    lubes: float = 0.0
    closing_cash: float = 0.0
    shortage: float = 0.0
    balance_cash: float = 0.0

    # Totals
    totals: Optional[Totals] = None

    # Raw OCR output for reference
    raw_text: str = ""

    # All extracted fields with confidence
    extracted_fields: list[DSRField] = Field(default_factory=list)


class ReviewRequest(BaseModel):
    record_id: str
    corrections: dict[str, Any] = Field(default_factory=dict)
    approved: bool = False


class ExportFormat(str, Enum):
    EXCEL = "excel"
    JSON = "json"
    CSV = "csv"


class ExportRequest(BaseModel):
    record_ids: list[str]
    format: ExportFormat = ExportFormat.EXCEL


class UploadResponse(BaseModel):
    id: str
    filename: str
    status: ProcessingStatus
    message: str


class ProcessResponse(BaseModel):
    record: DSRRecord
    message: str


class HistoryResponse(BaseModel):
    records: list[DSRRecord]
    total: int
    page: int
    per_page: int
