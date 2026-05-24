"""Field mapper module - maps parsed fields to DSR schema."""

from __future__ import annotations

import logging
from typing import Any

from backend.models.schemas import (
    CardAndUPI,
    CashPaid,
    DSRField,
    DSRRecord,
    Indent,
    Totals,
)

logger = logging.getLogger(__name__)


class FieldMapper:
    """Map extracted DSR fields to the structured DSR record schema."""

    def map_to_record(
        self,
        fields: list[DSRField],
        raw_text: str = "",
        filename: str = "",
        record_id: str = "",
    ) -> DSRRecord:
        """Map parsed fields to a DSRRecord."""
        record = DSRRecord(
            id=record_id,
            filename=filename,
            raw_text=raw_text,
            extracted_fields=fields,
        )

        field_dict: dict[str, DSRField] = {}
        for f in fields:
            if f.label not in field_dict or f.confidence > field_dict[f.label].confidence:
                field_dict[f.label] = f

        # Map core fields
        record.shift = self._get_str(field_dict, "shift")
        record.pump_no = self._get_str(field_dict, "pump_no")
        record.cashier = self._get_str(field_dict, "cashier")
        record.ms = self._get_str(field_dict, "ms")
        record.opening_reading = self._get_float(field_dict, "opening_reading")
        record.closing_reading = self._get_float(field_dict, "closing_reading")
        record.total_qty = self._get_float(field_dict, "total_qty")
        record.rate = self._get_float(field_dict, "rate")
        record.amount = self._get_float(field_dict, "amount")

        # Calculate total_qty if not found
        if record.total_qty == 0 and record.closing_reading > 0:
            record.total_qty = record.closing_reading - record.opening_reading

        # Calculate amount if not found
        if record.amount == 0 and record.total_qty > 0 and record.rate > 0:
            record.amount = round(record.total_qty * record.rate, 2)

        # HSD fields
        hsd_opening = self._get_float(field_dict, "hsd_opening")
        hsd_closing = self._get_float(field_dict, "hsd_closing")
        if hsd_opening > 0 or hsd_closing > 0:
            hsd_qty = self._get_float(field_dict, "hsd_qty")
            if hsd_qty == 0:
                hsd_qty = hsd_closing - hsd_opening
            record.hsd = {
                "opening_reading": hsd_opening,
                "closing_reading": hsd_closing,
                "total_qty": hsd_qty,
                "rate": self._get_float(field_dict, "hsd_rate"),
                "amount": self._get_float(field_dict, "hsd_amount"),
            }

        # Testing
        record.testing_litres = self._get_float(field_dict, "testing_litres")
        record.testing_amount = self._get_float(field_dict, "testing_amount")

        # Card & UPI
        card_total = self._get_float(field_dict, "card_amount")
        upi_total = self._get_float(field_dict, "upi_amount")
        record.card_and_upi = CardAndUPI(total=card_total + upi_total)

        # Indent
        indent_total = self._get_float(field_dict, "indent")
        record.indent = Indent(total=indent_total)

        # Cash
        cash_amount = self._get_float(field_dict, "cash_paid")
        record.cash_paid = CashPaid(
            collected_by=record.cashier,
            amount=cash_amount,
            total=cash_amount,
        )

        # Other fields
        record.expenditure = self._get_float(field_dict, "expenditure")
        record.lubes = self._get_float(field_dict, "lubes")
        record.closing_cash = self._get_float(field_dict, "closing_cash")
        record.shortage = self._get_float(field_dict, "shortage")
        record.balance_cash = self._get_float(field_dict, "balance_cash")

        # Calculate totals
        record.totals = Totals(
            total_sales_amount=record.amount,
            testing_amount=record.testing_amount,
            paytm_upi=upi_total,
            card_amount=card_total,
            cash_collected=cash_amount,
            expenditure=record.expenditure,
            indent=indent_total,
            shortage=record.shortage,
        )

        return record

    @staticmethod
    def _get_str(field_dict: dict[str, DSRField], key: str) -> str:
        if key in field_dict:
            return field_dict[key].value
        return ""

    @staticmethod
    def _get_float(field_dict: dict[str, DSRField], key: str) -> float:
        if key in field_dict:
            try:
                return float(field_dict[key].value)
            except (ValueError, TypeError):
                return 0.0
        return 0.0
