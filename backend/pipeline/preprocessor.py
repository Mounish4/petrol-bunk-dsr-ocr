"""Image preprocessing module.

Handles: Grayscale Conversion, Denoising (NLM), Adaptive Thresholding,
Contrast Enhancement, Skew Correction, Resize & Normalization.
"""

from __future__ import annotations

import logging
from typing import Optional

import cv2
import numpy as np
from numpy.typing import NDArray

logger = logging.getLogger(__name__)


class ImagePreprocessor:
    """Preprocess DSR images for optimal OCR results."""

    def __init__(
        self,
        target_width: int = 2000,
        denoise_strength: int = 10,
        adaptive_block_size: int = 11,
        adaptive_c: int = 2,
    ) -> None:
        self.target_width = target_width
        self.denoise_strength = denoise_strength
        self.adaptive_block_size = adaptive_block_size
        self.adaptive_c = adaptive_c

    def process(self, image: NDArray[np.uint8]) -> NDArray[np.uint8]:
        """Run full preprocessing pipeline on an image."""
        logger.info("Starting image preprocessing")

        img = self._resize(image)
        img = self._to_grayscale(img)
        img = self._denoise(img)
        img = self._enhance_contrast(img)
        img = self._correct_skew(img)
        img = self._adaptive_threshold(img)

        logger.info("Image preprocessing complete")
        return img

    def process_for_ocr(self, image: NDArray[np.uint8]) -> NDArray[np.uint8]:
        """Lighter preprocessing for OCR - keeps color info for TrOCR."""
        img = self._resize(image)
        img = self._denoise_color(img)
        img = self._enhance_contrast_color(img)
        img = self._correct_skew(img)
        return img

    def _resize(self, image: NDArray[np.uint8]) -> NDArray[np.uint8]:
        """Resize image maintaining aspect ratio."""
        h, w = image.shape[:2]
        if w <= self.target_width:
            return image
        scale = self.target_width / w
        new_h = int(h * scale)
        resized = cv2.resize(
            image, (self.target_width, new_h), interpolation=cv2.INTER_LANCZOS4
        )
        logger.debug(f"Resized from {w}x{h} to {self.target_width}x{new_h}")
        return resized

    def _to_grayscale(self, image: NDArray[np.uint8]) -> NDArray[np.uint8]:
        """Convert to grayscale if needed."""
        if len(image.shape) == 3:
            return cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        return image

    def _denoise(self, image: NDArray[np.uint8]) -> NDArray[np.uint8]:
        """Apply Non-Local Means denoising for grayscale."""
        return cv2.fastNlMeansDenoising(
            image, None, self.denoise_strength, 7, 21
        )

    def _denoise_color(self, image: NDArray[np.uint8]) -> NDArray[np.uint8]:
        """Apply Non-Local Means denoising for color images."""
        if len(image.shape) == 3:
            return cv2.fastNlMeansDenoisingColored(
                image, None, self.denoise_strength, self.denoise_strength, 7, 21
            )
        return cv2.fastNlMeansDenoising(
            image, None, self.denoise_strength, 7, 21
        )

    def _enhance_contrast(self, image: NDArray[np.uint8]) -> NDArray[np.uint8]:
        """Apply CLAHE contrast enhancement for grayscale."""
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        return clahe.apply(image)

    def _enhance_contrast_color(
        self, image: NDArray[np.uint8]
    ) -> NDArray[np.uint8]:
        """Apply CLAHE contrast enhancement for color images."""
        if len(image.shape) == 3:
            lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
            l_channel, a, b = cv2.split(lab)
            clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
            l_channel = clahe.apply(l_channel)
            lab = cv2.merge([l_channel, a, b])
            return cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)
        return self._enhance_contrast(image)

    def _correct_skew(self, image: NDArray[np.uint8]) -> NDArray[np.uint8]:
        """Detect and correct image skew."""
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image

        # Use Hough line detection to find skew angle
        edges = cv2.Canny(gray, 50, 150, apertureSize=3)
        lines = cv2.HoughLinesP(
            edges, 1, np.pi / 180, threshold=100,
            minLineLength=100, maxLineGap=10
        )

        if lines is None:
            return image

        angles: list[float] = []
        for line in lines:
            x1, y1, x2, y2 = line[0]
            angle = np.degrees(np.arctan2(y2 - y1, x2 - x1))
            if abs(angle) < 45:
                angles.append(angle)

        if not angles:
            return image

        median_angle = float(np.median(angles))
        if abs(median_angle) < 0.5:
            return image

        logger.debug(f"Correcting skew: {median_angle:.2f} degrees")
        h, w = image.shape[:2]
        center = (w // 2, h // 2)
        rotation_matrix = cv2.getRotationMatrix2D(center, median_angle, 1.0)
        rotated = cv2.warpAffine(
            image, rotation_matrix, (w, h),
            flags=cv2.INTER_CUBIC,
            borderMode=cv2.BORDER_REPLICATE,
        )
        return rotated

    def _adaptive_threshold(
        self, image: NDArray[np.uint8]
    ) -> NDArray[np.uint8]:
        """Apply adaptive thresholding for binarization."""
        if len(image.shape) == 3:
            image = self._to_grayscale(image)
        return cv2.adaptiveThreshold(
            image, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY, self.adaptive_block_size, self.adaptive_c,
        )

    def extract_regions(
        self, image: NDArray[np.uint8]
    ) -> list[dict[str, NDArray[np.uint8] | tuple[int, int, int, int]]]:
        """Extract text regions from preprocessed image."""
        if len(image.shape) == 3:
            gray = self._to_grayscale(image)
        else:
            gray = image

        binary = cv2.adaptiveThreshold(
            gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY_INV, 11, 2,
        )

        # Dilate to connect text regions
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (15, 3))
        dilated = cv2.dilate(binary, kernel, iterations=2)

        contours, _ = cv2.findContours(
            dilated, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
        )

        regions = []
        for contour in contours:
            x, y, w, h = cv2.boundingRect(contour)
            if w > 30 and h > 10:
                region = image[y : y + h, x : x + w]
                regions.append({
                    "image": region,
                    "bbox": (x, y, w, h),
                })

        # Sort top-to-bottom, left-to-right
        regions.sort(key=lambda r: (r["bbox"][1], r["bbox"][0]))
        return regions
