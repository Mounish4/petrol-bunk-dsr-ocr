"""Intelligent parsing module using RapidFuzz and custom DSR rules.

Handles: Fuzzy Matching, Label Normalization, Nearest Value Association,
Semantic Field Mapping, Data Validation & Cleaning.
"""

from __future__ import annotations

import logging
import re
from typing import Any, Optional

from rapidfuzz import fuzz, process

from backend.config import FUZZY_MATCH_THRESHOLD
from backend.models.schemas import DSRField

logger = logging.getLogger(__name__)

# DSR field labels and their common variations
DSR_LABEL_MAP: dict[str, list[str]] = {
    "shift": [
        "shift", "shift timing", "shift time", "duty time", "shift hours",
        "shift no", "shift number",
    ],
    "pump_no": [
        "pump no", "pump number", "pump", "pump #", "nozzle", "nozzle no",
        "dispenser", "dispenser no",
    ],
    "cashier": [
        "cashier", "cashier name", "operator", "attendant", "staff name",
        "employee", "collected by", "name",
    ],
    "ms": [
        "ms", "motor spirit", "petrol", "fuel type", "product",
    ],
    "opening_reading": [
        "opening reading", "opening", "open reading", "start reading",
        "opening meter", "op reading", "open", "opening rd",
    ],
    "closing_reading": [
        "closing reading", "closing", "close reading", "end reading",
        "closing meter", "cl reading", "close", "closing rd",
    ],
    "total_qty": [
        "total qty", "total quantity", "quantity", "qty", "total litres",
        "total liters", "volume", "sales qty", "total sales qty",
    ],
    "rate": [
        "rate", "price", "unit price", "rate per litre", "price per litre",
        "unit rate",
    ],
    "amount": [
        "amount", "total amount", "sales amount", "total sales",
        "total sales amount", "sale amount", "net amount",
    ],
    "testing_litres": [
        "testing litres", "testing liters", "test litres", "testing qty",
        "testing quantity", "test qty",
    ],
    "testing_amount": [
        "testing amount", "test amount", "testing value",
    ],
    "cash_paid": [
        "cash paid", "cash collected", "cash", "cash amount", "cash total",
        "total cash",
    ],
    "expenditure": [
        "expenditure", "expenses", "expense", "exp", "expenditures",
    ],
    "lubes": [
        "lubes", "lubricants", "lube", "oil", "lube sales",
    ],
    "closing_cash": [
        "closing cash", "balance", "closing balance", "cash balance",
        "net cash", "closing amt",
    ],
    "shortage": [
        "shortage", "short", "deficit", "shortfall", "excess/shortage",
        "excess shortage",
    ],
    "balance_cash": [
        "balance cash", "net balance", "final balance", "cash in hand",
        "hand cash",
    ],
    "card_amount": [
        "card amount", "card", "card total", "card payment", "card sales",
    ],
    "upi_amount": [
        "upi", "upi amount", "paytm", "paytm/upi", "online payment",
        "digital payment",
    ],
    "indent": [
        "indent", "indents", "indent amount", "credit", "credit sales",
    ],
    "hsd_opening": [
        "hsd opening", "diesel opening", "hsd open",
    ],
    "hsd_closing": [
        "hsd closing", "diesel closing", "hsd close",
    ],
    "hsd_qty": [
        "hsd qty", "diesel qty", "hsd quantity", "diesel quantity",
    ],
    "hsd_rate": [
        "hsd rate", "diesel rate", "diesel price",
    ],
    "hsd_amount": [
        "hsd amount", "diesel amount", "diesel sales",
    ],
}

# Build reverse lookup: variation -> canonical label
LABEL_LOOKUP: dict[str, str] = {}
for canonical, variations in DSR_LABEL_MAP.items():
    for var in variations:
        LABEL_LOOKUP[var.lower()] = canonical


class DSRParser:
    """Parse OCR results into structured DSR fields."""

    def __init__(self, threshold: int = FUZZY_MATCH_THRESHOLD) -> None:
        self.threshold = threshold
        self._all_labels = list(LABEL_LOOKUP.keys())

    def parse(
        self, ocr_results: list[dict[str, Any]]
    ) -> list[DSRField]:
        """Parse OCR results into structured DSR fields."""
        logger.info(f"Parsing {len(ocr_results)} OCR results")

        # Extract label-value pairs
        pairs = self._extract_label_value_pairs(ocr_results)
        logger.info(f"Extracted {len(pairs)} label-value pairs")

        # Map to DSR fields
        fields: list[DSRField] = []
        for label, value, confidence, source in pairs:
            canonical = self._match_label(label)
            if canonical:
                cleaned_value = self._clean_value(canonical, value)
                fields.append(
                    DSRField(
                        label=canonical,
                        value=cleaned_value,
                        confidence=confidence,
                        source=source,
                    )
                )

        # Validate fields
        fields = self._validate_fields(fields)
        logger.info(f"Parsed {len(fields)} DSR fields")
        return fields

    def _extract_label_value_pairs(
        self, ocr_results: list[dict[str, Any]]
    ) -> list[tuple[str, str, float, str]]:
        """Extract label-value pairs from OCR text lines.

        Uses both inline patterns (label: value) and nearest-value
        association for separate label and value regions.
        """
        pairs: list[tuple[str, str, float, str]] = []

        # Sort by position (top-to-bottom, left-to-right)
        sorted_results = sorted(
            ocr_results,
            key=lambda r: (
                self._get_y_center(r.get("bbox", [])),
                self._get_x_center(r.get("bbox", [])),
            ),
        )

        used_indices: set[int] = set()

        for i, result in enumerate(sorted_results):
            text = result.get("text", "").strip()
            confidence = result.get("confidence", 0.0)
            source = result.get("source", "paddleocr")

            if not text:
                continue

            # Try inline label:value patterns
            inline_pairs = self._parse_inline(text)
            if inline_pairs:
                for label, value in inline_pairs:
                    pairs.append((label, value, confidence, source))
                used_indices.add(i)
                continue

            # Try nearest value association
            if i not in used_indices and self._looks_like_label(text):
                value_result = self._find_nearest_value(
                    i, sorted_results, used_indices
                )
                if value_result:
                    idx, value_text = value_result
                    pairs.append((text, value_text, confidence, source))
                    used_indices.add(i)
                    used_indices.add(idx)

        return pairs

    def _parse_inline(self, text: str) -> list[tuple[str, str]]:
        """Parse inline label:value patterns."""
        pairs: list[tuple[str, str]] = []

        # Common patterns: "Label: Value", "Label = Value", "Label - Value"
        patterns = [
            r"(.+?)\s*[:=]\s*(.+)",
            r"(.+?)\s{3,}(.+)",  # Large space separation
        ]

        for pattern in patterns:
            match = re.match(pattern, text)
            if match:
                label = match.group(1).strip()
                value = match.group(2).strip()
                if label and value and self._looks_like_label(label):
                    pairs.append((label, value))
                    return pairs

        return pairs

    def _looks_like_label(self, text: str) -> bool:
        """Check if text looks like a DSR field label."""
        text_lower = text.lower().strip()

        # Direct match
        if text_lower in LABEL_LOOKUP:
            return True

        # Fuzzy match
        match = process.extractOne(
            text_lower, self._all_labels, scorer=fuzz.ratio
        )
        if match and match[1] >= self.threshold:
            return True

        # Check if it's mostly alphabetic (labels are usually text)
        alpha_ratio = sum(1 for c in text if c.isalpha()) / max(len(text), 1)
        return alpha_ratio > 0.6 and len(text) > 2

    def _match_label(self, text: str) -> str:
        """Match text to a canonical DSR label using fuzzy matching."""
        text_lower = text.lower().strip()

        # Direct match
        if text_lower in LABEL_LOOKUP:
            return LABEL_LOOKUP[text_lower]

        # Fuzzy match
        match = process.extractOne(
            text_lower, self._all_labels, scorer=fuzz.ratio
        )
        if match and match[1] >= self.threshold:
            return LABEL_LOOKUP[match[0]]

        return ""

    def _find_nearest_value(
        self,
        label_idx: int,
        results: list[dict[str, Any]],
        used: set[int],
    ) -> Optional[tuple[int, str]]:
        """Find the nearest value for a label using spatial proximity."""
        label_result = results[label_idx]
        label_bbox = label_result.get("bbox", [])
        label_y = self._get_y_center(label_bbox)
        label_x_right = self._get_x_right(label_bbox)

        best_idx: int = -1
        best_distance: float = float("inf")
        best_text: str = ""

        for j, result in enumerate(results):
            if j == label_idx or j in used:
                continue

            text = result.get("text", "").strip()
            if not text or not self._looks_like_value(text):
                continue

            bbox = result.get("bbox", [])
            y = self._get_y_center(bbox)
            x = self._get_x_left(bbox)

            # Prefer values to the right and on the same line
            y_dist = abs(y - label_y)
            x_dist = x - label_x_right

            if y_dist < 30 and x_dist > -20:
                distance = y_dist * 2 + max(x_dist, 0)
                if distance < best_distance:
                    best_distance = distance
                    best_idx = j
                    best_text = text

        if best_idx >= 0:
            return best_idx, best_text
        return None

    def _looks_like_value(self, text: str) -> bool:
        """Check if text looks like a numeric value."""
        cleaned = re.sub(r"[₹$,\s]", "", text)
        # Check if mostly numeric
        try:
            float(cleaned)
            return True
        except ValueError:
            pass
        # Could be a name or time string
        return len(text) < 50

    def _clean_value(self, field_name: str, value: str) -> str:
        """Clean and normalize a field value."""
        value = value.strip()

        # Remove currency symbols
        value = re.sub(r"[₹$]", "", value)

        # For numeric fields, extract the number
        numeric_fields = {
            "opening_reading", "closing_reading", "total_qty", "rate",
            "amount", "testing_litres", "testing_amount", "cash_paid",
            "expenditure", "lubes", "closing_cash", "shortage",
            "balance_cash", "card_amount", "upi_amount", "indent",
            "hsd_opening", "hsd_closing", "hsd_qty", "hsd_rate",
            "hsd_amount",
        }

        if field_name in numeric_fields:
            # Extract numeric value
            cleaned = re.sub(r"[,\s]", "", value)
            match = re.search(r"-?\d+\.?\d*", cleaned)
            if match:
                return match.group()

        return value

    def _validate_fields(self, fields: list[DSRField]) -> list[DSRField]:
        """Validate extracted fields for consistency."""
        validated: list[DSRField] = []
        seen_labels: set[str] = set()

        for field in fields:
            # Keep higher confidence duplicate
            if field.label in seen_labels:
                existing = next(
                    (f for f in validated if f.label == field.label), None
                )
                if existing and field.confidence > existing.confidence:
                    validated.remove(existing)
                    validated.append(field)
            else:
                validated.append(field)
                seen_labels.add(field.label)

        # Cross-validate: total_qty = closing_reading - opening_reading
        opening = self._get_numeric_field(validated, "opening_reading")
        closing = self._get_numeric_field(validated, "closing_reading")
        total_qty = self._get_numeric_field(validated, "total_qty")

        if opening is not None and closing is not None and total_qty is not None:
            expected = closing - opening
            if abs(expected - total_qty) > 1:
                logger.warning(
                    f"Qty mismatch: {closing} - {opening} = {expected}, "
                    f"but total_qty = {total_qty}"
                )

        return validated

    def _get_numeric_field(
        self, fields: list[DSRField], label: str
    ) -> Optional[float]:
        """Get numeric value of a field."""
        for f in fields:
            if f.label == label:
                try:
                    return float(f.value)
                except ValueError:
                    return None
        return None

    @staticmethod
    def _get_y_center(bbox: list[Any]) -> float:
        if not bbox:
            return 0.0
        if isinstance(bbox[0], list):
            return sum(p[1] for p in bbox) / len(bbox)
        if len(bbox) >= 4:
            return (bbox[1] + bbox[3]) / 2
        return 0.0

    @staticmethod
    def _get_x_center(bbox: list[Any]) -> float:
        if not bbox:
            return 0.0
        if isinstance(bbox[0], list):
            return sum(p[0] for p in bbox) / len(bbox)
        if len(bbox) >= 4:
            return (bbox[0] + bbox[2]) / 2
        return 0.0

    @staticmethod
    def _get_x_right(bbox: list[Any]) -> float:
        if not bbox:
            return 0.0
        if isinstance(bbox[0], list):
            return max(p[0] for p in bbox)
        if len(bbox) >= 4:
            return bbox[2]
        return 0.0

    @staticmethod
    def _get_x_left(bbox: list[Any]) -> float:
        if not bbox:
            return 0.0
        if isinstance(bbox[0], list):
            return min(p[0] for p in bbox)
        if len(bbox) >= 2:
            return bbox[0]
        return 0.0
