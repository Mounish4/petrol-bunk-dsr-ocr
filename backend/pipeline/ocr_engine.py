"""OCR engine module combining PaddleOCR and TrOCR.

PaddleOCR handles printed text; TrOCR handles handwritten text.
Results are combined with confidence scoring.
"""

from __future__ import annotations

import logging
from typing import Any, Optional

import cv2
import numpy as np
from numpy.typing import NDArray
from PIL import Image

from backend.config import (
    CONFIDENCE_THRESHOLD,
    PADDLEOCR_LANG,
    TROCR_MODEL,
    USE_GPU,
)

logger = logging.getLogger(__name__)


class OCRResult:
    """Single OCR detection result."""

    def __init__(
        self,
        text: str,
        confidence: float,
        bbox: list[list[float]],
        source: str = "paddleocr",
    ) -> None:
        self.text = text
        self.confidence = confidence
        self.bbox = bbox
        self.source = source

    def to_dict(self) -> dict[str, Any]:
        return {
            "text": self.text,
            "confidence": self.confidence,
            "bbox": self.bbox,
            "source": self.source,
        }


class PaddleOCREngine:
    """PaddleOCR wrapper for printed text recognition."""

    def __init__(self, lang: str = PADDLEOCR_LANG, use_gpu: bool = USE_GPU):
        self.lang = lang
        self.use_gpu = use_gpu
        self._ocr: Any = None

    def _get_ocr(self) -> Any:
        if self._ocr is None:
            from paddleocr import PaddleOCR

            self._ocr = PaddleOCR(
                use_angle_cls=True,
                lang=self.lang,
                use_gpu=self.use_gpu,
                show_log=False,
            )
            logger.info("PaddleOCR engine initialized")
        return self._ocr

    def recognize(self, image: NDArray[np.uint8]) -> list[OCRResult]:
        """Run PaddleOCR on an image."""
        ocr = self._get_ocr()
        results = ocr.ocr(image, cls=True)

        ocr_results: list[OCRResult] = []
        if results and results[0]:
            for line in results[0]:
                bbox = line[0]
                text = line[1][0]
                confidence = float(line[1][1])
                if confidence >= CONFIDENCE_THRESHOLD:
                    ocr_results.append(
                        OCRResult(
                            text=text,
                            confidence=confidence,
                            bbox=bbox,
                            source="paddleocr",
                        )
                    )

        logger.info(f"PaddleOCR found {len(ocr_results)} text regions")
        return ocr_results


class TrOCREngine:
    """TrOCR wrapper for handwritten text recognition."""

    def __init__(self, model_name: str = TROCR_MODEL, use_gpu: bool = USE_GPU):
        self.model_name = model_name
        self.use_gpu = use_gpu
        self._processor: Any = None
        self._model: Any = None

    def _load_model(self) -> None:
        if self._processor is None:
            from transformers import TrOCRProcessor, VisionEncoderDecoderModel

            self._processor = TrOCRProcessor.from_pretrained(self.model_name)
            self._model = VisionEncoderDecoderModel.from_pretrained(
                self.model_name
            )
            if self.use_gpu:
                import torch
                if torch.cuda.is_available():
                    self._model = self._model.cuda()
            logger.info(f"TrOCR model loaded: {self.model_name}")

    def recognize(
        self,
        image: NDArray[np.uint8],
        regions: list[dict[str, Any]] | None = None,
    ) -> list[OCRResult]:
        """Run TrOCR on image regions for handwritten text."""
        self._load_model()

        if regions is None:
            regions = [{"bbox": [0, 0, image.shape[1], image.shape[0]]}]

        results: list[OCRResult] = []

        for region in regions:
            bbox = region.get("bbox", [0, 0, image.shape[1], image.shape[0]])
            if len(bbox) == 4:
                x1, y1, x2, y2 = int(bbox[0]), int(bbox[1]), int(bbox[2]), int(bbox[3])
            elif len(bbox) >= 4 and isinstance(bbox[0], list):
                x1, y1 = int(bbox[0][0]), int(bbox[0][1])
                x2, y2 = int(bbox[2][0]), int(bbox[2][1])
            else:
                continue

            crop = image[y1:y2, x1:x2]
            if crop.size == 0:
                continue

            # Convert to PIL Image
            if len(crop.shape) == 2:
                pil_image = Image.fromarray(crop)
            else:
                pil_image = Image.fromarray(cv2.cvtColor(crop, cv2.COLOR_BGR2RGB))

            try:
                import torch

                pixel_values = self._processor(
                    pil_image, return_tensors="pt"
                ).pixel_values

                if self.use_gpu and torch.cuda.is_available():
                    pixel_values = pixel_values.cuda()

                with torch.no_grad():
                    generated_ids = self._model.generate(pixel_values)

                text = self._processor.batch_decode(
                    generated_ids, skip_special_tokens=True
                )[0].strip()

                if text:
                    results.append(
                        OCRResult(
                            text=text,
                            confidence=0.7,  # TrOCR doesn't provide confidence
                            bbox=[
                                [x1, y1], [x2, y1], [x2, y2], [x1, y2]
                            ],
                            source="trocr",
                        )
                    )
            except Exception as e:
                logger.warning(f"TrOCR recognition failed for region: {e}")

        logger.info(f"TrOCR found {len(results)} text regions")
        return results


class CombinedOCREngine:
    """Combines PaddleOCR and TrOCR results with confidence scoring."""

    def __init__(self) -> None:
        self.paddle_engine = PaddleOCREngine()
        self.trocr_engine = TrOCREngine()

    def recognize(
        self,
        image: NDArray[np.uint8],
        use_trocr: bool = True,
    ) -> list[OCRResult]:
        """Run both OCR engines and combine results."""
        # Always run PaddleOCR
        paddle_results = self.paddle_engine.recognize(image)

        if not use_trocr:
            return paddle_results

        # Run TrOCR on regions with low PaddleOCR confidence
        low_confidence_regions = [
            {"bbox": self._flatten_bbox(r.bbox)}
            for r in paddle_results
            if r.confidence < 0.8
        ]

        trocr_results: list[OCRResult] = []
        if low_confidence_regions:
            try:
                trocr_results = self.trocr_engine.recognize(
                    image, low_confidence_regions
                )
            except Exception as e:
                logger.warning(f"TrOCR failed, using PaddleOCR only: {e}")

        # Merge results - prefer higher confidence
        combined = self._merge_results(paddle_results, trocr_results)
        logger.info(
            f"Combined OCR: {len(combined)} results "
            f"({len(paddle_results)} paddle, {len(trocr_results)} trocr)"
        )
        return combined

    def _flatten_bbox(self, bbox: list[list[float]]) -> list[float]:
        """Convert polygon bbox to [x1, y1, x2, y2]."""
        if not bbox:
            return [0, 0, 0, 0]
        if isinstance(bbox[0], list):
            xs = [p[0] for p in bbox]
            ys = [p[1] for p in bbox]
            return [min(xs), min(ys), max(xs), max(ys)]
        return bbox

    def _merge_results(
        self,
        paddle_results: list[OCRResult],
        trocr_results: list[OCRResult],
    ) -> list[OCRResult]:
        """Merge OCR results, preferring higher confidence."""
        if not trocr_results:
            return paddle_results

        merged: list[OCRResult] = []
        used_trocr: set[int] = set()

        for pr in paddle_results:
            p_bbox = self._flatten_bbox(pr.bbox)
            best = pr

            for i, tr in enumerate(trocr_results):
                if i in used_trocr:
                    continue
                t_bbox = self._flatten_bbox(tr.bbox)
                if self._bbox_overlap(p_bbox, t_bbox) > 0.5:
                    if tr.confidence > pr.confidence:
                        best = OCRResult(
                            text=tr.text,
                            confidence=tr.confidence,
                            bbox=pr.bbox,
                            source="combined",
                        )
                    used_trocr.add(i)
                    break

            merged.append(best)

        # Add any unmatched TrOCR results
        for i, tr in enumerate(trocr_results):
            if i not in used_trocr:
                merged.append(tr)

        return merged

    def _bbox_overlap(
        self, bbox1: list[float], bbox2: list[float]
    ) -> float:
        """Calculate IoU overlap between two bounding boxes."""
        x1 = max(bbox1[0], bbox2[0])
        y1 = max(bbox1[1], bbox2[1])
        x2 = min(bbox1[2], bbox2[2])
        y2 = min(bbox1[3], bbox2[3])

        if x2 <= x1 or y2 <= y1:
            return 0.0

        intersection = (x2 - x1) * (y2 - y1)
        area1 = (bbox1[2] - bbox1[0]) * (bbox1[3] - bbox1[1])
        area2 = (bbox2[2] - bbox2[0]) * (bbox2[3] - bbox2[1])
        union = area1 + area2 - intersection

        return intersection / union if union > 0 else 0.0
