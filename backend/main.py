"""Petrol Bunk DSR OCR Pipeline - FastAPI Backend.

100% Local OCR pipeline for extracting structured data from
Daily Sales Report (DSR) images. Supports printed and handwritten text.
"""

from __future__ import annotations

import logging
import sys

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from backend.config import FRONTEND_URL, HOST, PORT, UPLOAD_DIR
from backend.routers import export, history, process, upload

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Petrol Bunk DSR OCR Pipeline",
    description=(
        "Extract structured data from Daily Sales Report images using "
        "PaddleOCR, TrOCR, and intelligent parsing with RapidFuzz. "
        "Supports printed and handwritten DSR sheets."
    ),
    version="1.0.0",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_URL, "http://localhost:3000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount upload directory for serving images
app.mount("/uploads", StaticFiles(directory=str(UPLOAD_DIR)), name="uploads")

# Include routers
app.include_router(upload.router)
app.include_router(process.router)
app.include_router(export.router)
app.include_router(history.router)


@app.get("/")
async def root() -> dict[str, str]:
    return {
        "name": "Petrol Bunk DSR OCR Pipeline",
        "version": "1.0.0",
        "docs": "/docs",
    }


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "backend.main:app",
        host=HOST,
        port=PORT,
        reload=True,
    )
