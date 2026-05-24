"""Application configuration."""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "uploads"
STORAGE_DIR = BASE_DIR / "storage" / "data"
TEMPLATE_DIR = BASE_DIR / "templates"
EXPORT_DIR = BASE_DIR / "exports"

# Ensure directories exist
for d in [UPLOAD_DIR, STORAGE_DIR, TEMPLATE_DIR, EXPORT_DIR]:
    d.mkdir(parents=True, exist_ok=True)

# OCR Settings
PADDLEOCR_LANG = os.getenv("PADDLEOCR_LANG", "en")
USE_GPU = os.getenv("USE_GPU", "false").lower() == "true"
CONFIDENCE_THRESHOLD = float(os.getenv("CONFIDENCE_THRESHOLD", "0.5"))

# TrOCR model for handwritten text
TROCR_MODEL = os.getenv("TROCR_MODEL", "microsoft/trocr-base-handwritten")

# Fuzzy matching threshold (0-100)
FUZZY_MATCH_THRESHOLD = int(os.getenv("FUZZY_MATCH_THRESHOLD", "70"))

# Server
HOST = os.getenv("HOST", "0.0.0.0")
PORT = int(os.getenv("PORT", "8000"))
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:3000")
