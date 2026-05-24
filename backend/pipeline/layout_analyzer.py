"""Layout analysis module using PP-Structure.

Handles: Table Detection, Row & Column Detection, Cell Segmentation,
Reading Order Detection, Section Classification.
"""

from __future__ import annotations

import logging
from typing import Any, Optional

import cv2
import numpy as np
from numpy.typing import NDArray

logger = logging.getLogger(__name__)


class LayoutAnalyzer:
    """Analyze document layout using PaddleOCR PP-Structure."""

    def __init__(self, use_gpu: bool = False, lang: str = "en") -> None:
        self.use_gpu = use_gpu
        self.lang = lang
        self._table_engine: Any = None
        self._structure_engine: Any = None

    def _get_table_engine(self) -> Any:
        """Lazy-load PP-Structure table engine."""
        if self._table_engine is None:
            try:
                from ppstructure.table.predict_table import TableSystem
                from paddleocr import PPStructure

                self._table_engine = PPStructure(
                    table=True,
                    ocr=True,
                    show_log=False,
                    use_gpu=self.use_gpu,
                    lang=self.lang,
                )
                logger.info("PP-Structure table engine initialized")
            except ImportError:
                logger.warning(
                    "PP-Structure not available, using fallback layout analysis"
                )
        return self._table_engine

    def analyze(self, image: NDArray[np.uint8]) -> dict[str, Any]:
        """Analyze document layout and extract structure."""
        logger.info("Starting layout analysis")

        result: dict[str, Any] = {
            "tables": [],
            "text_regions": [],
            "sections": [],
            "reading_order": [],
        }

        # Try PP-Structure first
        engine = self._get_table_engine()
        if engine is not None:
            try:
                pp_result = engine(image)
                result = self._parse_ppstructure_result(pp_result, image)
                logger.info(
                    f"PP-Structure found {len(result['tables'])} tables, "
                    f"{len(result['text_regions'])} text regions"
                )
                return result
            except Exception as e:
                logger.warning(f"PP-Structure analysis failed: {e}")

        # Fallback: custom table detection
        result = self._fallback_analysis(image)
        logger.info("Fallback layout analysis complete")
        return result

    def _parse_ppstructure_result(
        self, pp_result: list[dict[str, Any]], image: NDArray[np.uint8]
    ) -> dict[str, Any]:
        """Parse PP-Structure output into structured format."""
        tables = []
        text_regions = []

        for item in pp_result:
            region_type = item.get("type", "")
            bbox = item.get("bbox", [])
            res = item.get("res", {})

            if region_type == "table":
                table_data = self._extract_table_cells(res, bbox, image)
                tables.append(table_data)
            elif region_type == "text":
                text_regions.append({
                    "bbox": bbox,
                    "text": res.get("text", ""),
                    "confidence": res.get("confidence", 0.0),
                })

        # Build reading order
        all_regions = []
        for i, t in enumerate(tables):
            all_regions.append({
                "type": "table",
                "index": i,
                "bbox": t.get("bbox", [0, 0, 0, 0]),
            })
        for i, tr in enumerate(text_regions):
            all_regions.append({
                "type": "text",
                "index": i,
                "bbox": tr["bbox"],
            })

        reading_order = sorted(
            all_regions, key=lambda r: (r["bbox"][1], r["bbox"][0])
        )

        return {
            "tables": tables,
            "text_regions": text_regions,
            "sections": self._classify_sections(tables, text_regions),
            "reading_order": reading_order,
        }

    def _extract_table_cells(
        self, res: Any, bbox: list[int], image: NDArray[np.uint8]
    ) -> dict[str, Any]:
        """Extract individual cells from a detected table."""
        cells = []
        if isinstance(res, dict) and "cell_bbox" in res:
            for cell_bbox in res["cell_bbox"]:
                x1, y1, x2, y2 = cell_bbox[:4]
                cell_img = image[int(y1):int(y2), int(x1):int(x2)]
                cells.append({
                    "bbox": [x1, y1, x2, y2],
                    "image": cell_img,
                })
        elif isinstance(res, list):
            for entry in res:
                if isinstance(entry, dict):
                    cells.append({
                        "text": entry.get("text", ""),
                        "confidence": entry.get("confidence", 0.0),
                        "bbox": entry.get("text_region", []),
                    })

        return {
            "bbox": bbox,
            "cells": cells,
            "rows": self._organize_into_rows(cells),
        }

    def _organize_into_rows(
        self, cells: list[dict[str, Any]]
    ) -> list[list[dict[str, Any]]]:
        """Organize cells into rows based on vertical position."""
        if not cells:
            return []

        # Sort by vertical position
        sorted_cells = sorted(
            cells,
            key=lambda c: c.get("bbox", [0, 0, 0, 0])[1]
            if isinstance(c.get("bbox"), list) and len(c["bbox"]) >= 2
            else 0,
        )

        rows: list[list[dict[str, Any]]] = []
        current_row: list[dict[str, Any]] = []
        last_y = -1
        row_threshold = 15

        for cell in sorted_cells:
            bbox = cell.get("bbox", [0, 0, 0, 0])
            y = bbox[1] if isinstance(bbox, list) and len(bbox) >= 2 else 0

            if last_y == -1 or abs(y - last_y) < row_threshold:
                current_row.append(cell)
            else:
                if current_row:
                    current_row.sort(
                        key=lambda c: c.get("bbox", [0])[0]
                        if isinstance(c.get("bbox"), list) and c["bbox"]
                        else 0
                    )
                    rows.append(current_row)
                current_row = [cell]
            last_y = y

        if current_row:
            current_row.sort(
                key=lambda c: c.get("bbox", [0])[0]
                if isinstance(c.get("bbox"), list) and c["bbox"]
                else 0
            )
            rows.append(current_row)

        return rows

    def _classify_sections(
        self,
        tables: list[dict[str, Any]],
        text_regions: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        """Classify document sections (header, body, footer)."""
        sections = []
        if tables:
            sections.append({"type": "data_table", "count": len(tables)})
        if text_regions:
            sections.append({"type": "text_block", "count": len(text_regions)})
        return sections

    def _fallback_analysis(
        self, image: NDArray[np.uint8]
    ) -> dict[str, Any]:
        """Fallback layout analysis using OpenCV when PP-Structure unavailable."""
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image

        # Detect horizontal and vertical lines (table structure)
        horizontal_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (40, 1))
        vertical_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (1, 40))

        binary = cv2.adaptiveThreshold(
            gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY_INV, 11, 2,
        )

        horizontal_lines = cv2.morphologyEx(
            binary, cv2.MORPH_OPEN, horizontal_kernel, iterations=2
        )
        vertical_lines = cv2.morphologyEx(
            binary, cv2.MORPH_OPEN, vertical_kernel, iterations=2
        )

        # Combine lines to find table structure
        table_mask = cv2.add(horizontal_lines, vertical_lines)

        contours, _ = cv2.findContours(
            table_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
        )

        tables = []
        for contour in contours:
            x, y, w, h = cv2.boundingRect(contour)
            if w > 100 and h > 50:
                tables.append({
                    "bbox": [x, y, x + w, y + h],
                    "cells": [],
                    "rows": [],
                })

        # Find text regions (areas between lines)
        text_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (20, 3))
        text_dilated = cv2.dilate(binary, text_kernel, iterations=2)

        text_contours, _ = cv2.findContours(
            text_dilated, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
        )

        text_regions = []
        for contour in text_contours:
            x, y, w, h = cv2.boundingRect(contour)
            if w > 30 and h > 10:
                text_regions.append({
                    "bbox": [x, y, x + w, y + h],
                    "text": "",
                    "confidence": 0.0,
                })

        text_regions.sort(key=lambda r: (r["bbox"][1], r["bbox"][0]))

        return {
            "tables": tables,
            "text_regions": text_regions,
            "sections": self._classify_sections(tables, text_regions),
            "reading_order": [
                {"type": "text", "index": i, "bbox": r["bbox"]}
                for i, r in enumerate(text_regions)
            ],
        }
