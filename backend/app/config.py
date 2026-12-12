"""Application configuration and constants for G-Eye backend."""

from pathlib import Path

APP_NAME = "G-Eye – Diabetic Retinopathy Screening System"
APP_VERSION = "1.0.0"

# Base paths
BACKEND_DIR = Path(__file__).resolve().parent.parent
MODELS_DIR = BACKEND_DIR / "models"
DATA_DIR = BACKEND_DIR / "data"
UPLOADS_DIR = DATA_DIR / "uploads"

MODEL_FILENAME = "dr_cnn_model.pth"
MODEL_PATH = MODELS_DIR / MODEL_FILENAME
DB_PATH = DATA_DIR / "g_eye.db"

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

# Allowed image formats and upload size limit
ALLOWED_EXTENSIONS: set[str] = {".png", ".jpg", ".jpeg", ".bmp", ".webp", ".tif", ".tiff"}
MAX_FILE_SIZE_BYTES: int = 15 * 1024 * 1024  # 15 MB

DISCLAIMER_TEXT = (
    "Educational & Experimental Screening Prototype Only: G-Eye screens retinal "
    "fundus images for Diabetic Retinopathy and is NOT a medical diagnosis. "
    "Displayed percentages are uncalibrated softmax model scores—not clinical "
    "probabilities or diagnostic certainty. Always consult a qualified "
    "ophthalmologist or healthcare professional for medical evaluation."
)
