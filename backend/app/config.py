"""Application configuration and constants for OptiScan backend."""

import os
from pathlib import Path

APP_NAME = "OptiScan – Diabetic Retinopathy Screening System"
APP_VERSION = "1.0.0"

# Base paths
BACKEND_DIR = Path(__file__).resolve().parent.parent
MODELS_DIR = BACKEND_DIR / "models"
DATA_DIR = BACKEND_DIR / "data"
UPLOADS_DIR = DATA_DIR / "uploads"

MODEL_FILENAME = "dr_cnn_model.pth"
MODEL_PATH = Path(os.getenv("OPTISCAN_MODEL_PATH", str(MODELS_DIR / MODEL_FILENAME)))

# Preserve the existing SQLite database filename (g_eye.db) so historical
# screening records remain accessible without destructive migration.
# Set OPTISCAN_DB_PATH to override the database location in deployments.
DB_PATH = Path(os.getenv("OPTISCAN_DB_PATH", str(DATA_DIR / "g_eye.db")))

# Exact output class order from Kaggle Diabetic Retinopathy training
CLASS_NAMES: list[str] = [
    "Mild",
    "Moderate",
    "No_DR",
    "Proliferate_DR",
    "Severe",
]

# Exact preprocessing input dimensions
IMAGE_SIZE: tuple[int, int] = (224, 224)

# Allowed image formats, upload size limit, and decompression-bomb safeguards
ALLOWED_EXTENSIONS: set[str] = {".png", ".jpg", ".jpeg", ".bmp", ".webp", ".tif", ".tiff"}
ALLOWED_IMAGE_FORMATS: set[str] = {"PNG", "JPEG", "MPO", "BMP", "WEBP", "TIFF"}
MAX_FILE_SIZE_BYTES: int = 15 * 1024 * 1024  # 15 MB
MAX_IMAGE_DIMENSION: int = 8192  # Max width or height in pixels
MAX_IMAGE_PIXELS: int = 40_000_000  # 40 megapixels max decoded pixel count
UPLOAD_READ_CHUNK_BYTES: int = 1024 * 1024  # 1 MB streaming read chunks

# Default CORS origins (override via comma-separated CORS_ORIGINS env var)
DEFAULT_CORS_ORIGINS: list[str] = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "https://optiscan-sigma.vercel.app",
    "https://optiscan-ryde.vercel.app",
]


def get_cors_origins() -> list[str]:
    """Return configured CORS origins, falling back to DEFAULT_CORS_ORIGINS."""
    raw = os.getenv("CORS_ORIGINS", "").strip()
    if not raw:
        return list(DEFAULT_CORS_ORIGINS)
    origins = [origin.strip() for origin in raw.split(",") if origin.strip()]
    return origins or list(DEFAULT_CORS_ORIGINS)


DISCLAIMER_TEXT = (
    "Educational & Experimental Screening Prototype Only: OptiScan screens retinal "
    "fundus images for Diabetic Retinopathy and is NOT a medical diagnosis. "
    "Displayed percentages are uncalibrated softmax model scores—not clinical "
    "probabilities or diagnostic certainty. Always consult a qualified "
    "ophthalmologist or healthcare professional for medical evaluation."
)
