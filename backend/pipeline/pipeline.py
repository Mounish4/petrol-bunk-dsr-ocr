"""Complete DSR OCR Pipeline orchestration.

Coordinates all pipeline stages:
1. Image Input → 2. Pre-processing → 3. Layout Analysis →
4. Text Detection → 5. Text Recognition → 6. Intelligent Parsing →
7. Field Mapping → 8. Structured JSON Output
"""

from __future__ import annotations

import logging
import uuid
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from numpy.typing import NDArray

from backend.models.schemas import DSRRecord, ProcessingStatus
from backend.pipeline.field_mapper import FieldMapper
from backend.pipeline.layout_analyzer import LayoutAnalyzer
from backend.pipeline.ocr_engine import CombinedOCREngine
from backend.pipeline.parser import DSRParser
from backend.pipeline.preprocessor import ImagePreprocessor

logger = logging.getLogger(__name__)


class DSRPipeline:
    """End-to-end DSR OCR processing pipeline."""

    def __init__(self, use_gpu: bool = False) -> None:
        self.preprocessor = ImagePreprocessor()
        self.layout_analyzer = LayoutAnalyzer(use_gpu=use_gpu)
        self.ocr_engine = CombinedOCREngine()
        self.parser = DSRParser()
        self.field_mapper = FieldMapper()

    def process_image(
        self,
        image_path: str,
        use_trocr: bool = True,
    ) -> DSRRecord:
        """Process a DSR image through the complete pipeline."""
        record_id = str(uuid.uuid4())
        filename = Path(image_path).name

        logger.info(f"Processing {filename} (id: {record_id})")

        try:
            # 1. Load image
            image = self._load_image(image_path)
            if image is None:
                raise ValueError(f"Failed to load image: {image_path}")

            # 2. Pre-processing
            preprocessed = self.preprocessor.process_for_ocr(image)

            # 3. Layout Analysis
            layout = self.layout_analyzer.analyze(image)
            logger.info(
                f"Layout: {len(layout.get('tables', []))} tables, "
                f"{len(layout.get('text_regions', []))} text regions"
            )

            # 4 & 5. Text Detection + Recognition (OCR)
            ocr_results = self.ocr_engine.recognize(
                preprocessed, use_trocr=use_trocr
            )

            # Convert OCR results to dicts for parser
            ocr_dicts = [r.to_dict() for r in ocr_results]
            raw_text = "\n".join(r.text for r in ocr_results)

            # 6. Intelligent Parsing
            fields = self.parser.parse(ocr_dicts)

            # 7. Field Mapping → 8. Structured Output
            record = self.field_mapper.map_to_record(
                fields=fields,
                raw_text=raw_text,
                filename=filename,
                record_id=record_id,
            )
            record.status = ProcessingStatus.COMPLETED

            logger.info(
                f"Pipeline complete for {filename}: "
                f"{len(fields)} fields extracted"
            )
            return record

        except Exception as e:
            logger.error(f"Pipeline failed for {filename}: {e}")
            return DSRRecord(
                id=record_id,
                filename=filename,
                status=ProcessingStatus.FAILED,
                raw_text=str(e),
            )

    def process_pdf(
        self, pdf_path: str, use_trocr: bool = True
    ) -> list[DSRRecord]:
        """Process a multi-page PDF."""
        try:
            from pdf2image import convert_from_path

            images = convert_from_path(pdf_path)
            records: list[DSRRecord] = []

            for i, pil_image in enumerate(images):
                img_array = np.array(pil_image)
                img_bgr = cv2.cvtColor(img_array, cv2.COLOR_RGB2BGR)

                # Save temp image for processing
                temp_path = Path(pdf_path).parent / f"_temp_page_{i}.png"
                cv2.imwrite(str(temp_path), img_bgr)

                record = self.process_image(str(temp_path), use_trocr)
                record.filename = f"{Path(pdf_path).name}_page_{i + 1}"
                records.append(record)

                # Clean up temp file
                temp_path.unlink(missing_ok=True)

            return records

        except ImportError:
            logger.error("pdf2image not installed, cannot process PDF")
            return [
                DSRRecord(
                    id=str(uuid.uuid4()),
                    filename=Path(pdf_path).name,
                    status=ProcessingStatus.FAILED,
                    raw_text="PDF processing requires pdf2image library",
                )
            ]

    def _load_image(self, image_path: str) -> NDArray[np.uint8] | None:
        """Load image from file path."""
        image = cv2.imread(image_path)
        if image is None:
            # Try PIL as fallback
            try:
                from PIL import Image

                pil_img = Image.open(image_path)
                image = np.array(pil_img)
                if len(image.shape) == 3:
                    image = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)
            except Exception:
                return None
        return image
