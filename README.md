# Petrol Bunk DSR OCR Pipeline

**From DSR Image → Structured Data → Excel Templates → Export**

A 100% local OCR pipeline for extracting structured data from petrol bunk Daily Sales Report (DSR) sheets. Works with both printed and handwritten DSR documents.

## Features

- **Multi-Engine OCR**: PaddleOCR for printed text + TrOCR (Hugging Face) for handwritten text
- **Intelligent Parsing**: RapidFuzz fuzzy matching with custom DSR field rules
- **Layout Analysis**: PP-Structure for table detection and cell segmentation
- **Multi-Format Export**: Excel (.xlsx), JSON (.json), CSV (.csv)
- **Excel Template Auto-Fill**: Automatically fills DSR Excel templates with extracted data
- **Review & Verify**: Interactive UI to verify and correct extracted values
- **History & Search**: Browse, search, and manage processed DSR records
- **Audit Trail**: Full audit logging of all operations
- **100% Local**: No API costs, all processing runs on your machine

## Tech Stack

### OCR & Layout
- PaddleOCR 2.7+ (printed text recognition)
- TrOCR - Hugging Face (handwritten text recognition)
- PP-Structure (layout/table detection)
- OpenCV (image preprocessing)
- NumPy

### Parsing & NLP
- RapidFuzz (fuzzy string matching)
- Regex (pattern extraction)
- Custom DSR Parser (Python)

### Backend & API
- FastAPI
- Uvicorn
- Pydantic

### Frontend
- React 18
- React Dropzone (file upload)
- React Router
- Axios

### Export
- OpenPyXL (Excel)
- pandas
- JSON/CSV

## Pipeline Flow

```
1. Image/PDF Input → 2. Pre-processing → 3. Layout Analysis →
4. Text Detection → 5. Text Recognition (PaddleOCR + TrOCR) →
6. Intelligent Parsing (RapidFuzz) → 7. Field Mapping →
8. Structured JSON → 9. Excel Template Fill →
10. Export (Excel/JSON/CSV) → 11. Review & Verify → 12. Archive
```

## Quick Start

### Prerequisites
- Python 3.10+
- Node.js 18+

### Backend Setup

```bash
# Create virtual environment
cd backend
python -m venv venv
source venv/bin/activate  # Linux/Mac
# or: venv\Scripts\activate  # Windows

# Install dependencies
pip install -r requirements.txt

# Run the server
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

### Frontend Setup

```bash
cd frontend
npm install
npm start
```

### Docker Setup

```bash
docker-compose up --build
```

## API Documentation

Once the backend is running, visit:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

### Key Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/upload/` | POST | Upload DSR image/PDF |
| `/api/process/{file_id}` | POST | Process uploaded file through OCR pipeline |
| `/api/process/review` | POST | Review and correct extracted data |
| `/api/export/` | POST | Export records (Excel/JSON/CSV) |
| `/api/export/{id}/{format}` | GET | Quick export single record |
| `/api/history/` | GET | List all processed records |
| `/api/history/{id}` | GET | Get specific record |
| `/health` | GET | Health check |

## Supported DSR Fields

The parser extracts these fields with fuzzy matching:

- **Core**: Shift, Pump No, Cashier, MS type
- **Readings**: Opening Reading, Closing Reading, Total Qty
- **Pricing**: Rate, Amount
- **HSD (Diesel)**: Opening, Closing, Qty, Rate, Amount
- **Financial**: Cash Paid, Card & UPI, Indent, Expenditure
- **Balance**: Lubes, Closing Cash, Shortage, Balance Cash
- **Totals**: All summary calculations

## Image Preprocessing Pipeline

1. **Resize & Normalize**: Scale to optimal size
2. **Grayscale Conversion**: Convert to grayscale
3. **Denoising (NLM)**: Non-Local Means denoising
4. **Contrast Enhancement**: CLAHE adaptive contrast
5. **Skew Correction**: Hough line-based deskewing
6. **Adaptive Thresholding**: Binarization for OCR

## Configuration

Environment variables:

| Variable | Default | Description |
|----------|---------|-------------|
| `USE_GPU` | `false` | Enable GPU acceleration |
| `PADDLEOCR_LANG` | `en` | OCR language |
| `CONFIDENCE_THRESHOLD` | `0.5` | Minimum OCR confidence |
| `FUZZY_MATCH_THRESHOLD` | `70` | Fuzzy matching threshold (0-100) |
| `TROCR_MODEL` | `microsoft/trocr-base-handwritten` | TrOCR model name |
| `FRONTEND_URL` | `http://localhost:3000` | Frontend URL for CORS |

## Project Structure

```
petrol-bunk-dsr-ocr/
├── backend/
│   ├── main.py                 # FastAPI application
│   ├── config.py               # Configuration
│   ├── models/
│   │   └── schemas.py          # Pydantic models
│   ├── pipeline/
│   │   ├── preprocessor.py     # Image preprocessing (OpenCV)
│   │   ├── layout_analyzer.py  # PP-Structure layout analysis
│   │   ├── ocr_engine.py       # PaddleOCR + TrOCR
│   │   ├── parser.py           # RapidFuzz intelligent parsing
│   │   ├── field_mapper.py     # DSR field mapping
│   │   └── pipeline.py         # Pipeline orchestration
│   ├── export/
│   │   ├── excel_exporter.py   # OpenPyXL Excel export
│   │   ├── json_exporter.py    # JSON export
│   │   └── csv_exporter.py     # CSV export
│   ├── storage/
│   │   └── archive.py          # File-based storage & audit
│   ├── routers/
│   │   ├── upload.py           # Upload endpoints
│   │   ├── process.py          # Processing endpoints
│   │   ├── export.py           # Export endpoints
│   │   └── history.py          # History endpoints
│   └── templates/
│       └── dsr_template.xlsx   # Auto-generated DSR template
├── frontend/
│   ├── src/
│   │   ├── App.js              # Main application
│   │   ├── components/
│   │   │   ├── Upload.jsx      # Drag-and-drop upload
│   │   │   ├── ReviewVerify.jsx# Review & correct values
│   │   │   ├── Export.jsx      # Multi-format export
│   │   │   └── History.jsx     # Record history & search
│   │   ├── services/
│   │   │   └── api.js          # API client
│   │   └── styles/
│   │       └── App.css         # Styling
│   └── public/
│       └── index.html
├── docker-compose.yml
└── README.md
```

## Key Benefits

- **100% Local**: No API costs - all OCR and processing runs locally
- **Dual OCR**: Works on both handwritten and printed DSR sheets
- **High Accuracy**: Fuzzy matching ensures accurate field mapping
- **Excel Templates**: Auto-fills standard DSR Excel templates
- **Multi-Format**: Export to Excel, JSON, or CSV
- **Audit Trail**: Complete history of all operations
- **Scalable**: Production-ready FastAPI backend

## License

MIT
