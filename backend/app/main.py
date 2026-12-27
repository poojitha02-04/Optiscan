"""FastAPI entry point and Diabetic Retinopathy API routes for OptiScan."""

from __future__ import annotations

from contextlib import asynccontextmanager
import io
import logging
from pathlib import Path
import sqlite3
from typing import Optional
import warnings

from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from PIL import Image, UnidentifiedImageError

from app.config import (
    ALLOWED_EXTENSIONS,
    ALLOWED_IMAGE_FORMATS,
    APP_NAME,
    APP_VERSION,
    CLASS_NAMES,
    DB_PATH,
    DISCLAIMER_TEXT,
    MAX_FILE_SIZE_BYTES,
    MAX_IMAGE_DIMENSION,
    MAX_IMAGE_PIXELS,
    MODEL_PATH,
    UPLOAD_READ_CHUNK_BYTES,
    get_cors_origins,
)
from app.database import (
    delete_prediction,
    get_prediction_by_id,
    init_db,
    insert_prediction,
    list_predictions,
    update_stored_image_name,
)
from app.model import DRModelService, ModelNotReadyError
from app.schemas import HealthResponse, HistoryResponse, PredictionRecord

logger = logging.getLogger(__name__)

# Enforce global Pillow decompression-bomb limit at module load.
Image.MAX_IMAGE_PIXELS = MAX_IMAGE_PIXELS


async def _read_upload_bounded(file: UploadFile, max_bytes: int) -> bytes:
    """Read an uploaded file in bounded chunks to prevent memory exhaustion."""
    chunks: list[bytes] = []
    total_read = 0

    while True:
        chunk = await file.read(UPLOAD_READ_CHUNK_BYTES)
        if not chunk:
            break
        total_read += len(chunk)
        if total_read > max_bytes:
            raise HTTPException(
                status_code=413,
                detail=(
                    f"Image exceeds the {max_bytes // (1024 * 1024)} MB maximum upload size."
                ),
            )
        chunks.append(chunk)

    return b"".join(chunks)


def _decode_and_validate_image(raw_bytes: bytes) -> tuple[Image.Image, int, int]:
    """Safely validate image format, dimensions, pixel count, and decode to RGB."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(raw_bytes)) as img:
                img_format = (img.format or "").upper()
                if img_format not in ALLOWED_IMAGE_FORMATS:
                    raise HTTPException(
                        status_code=400,
                        detail=(
                            f"Unsupported or unrecognized image format '{img_format or 'unknown'}'. "
                            f"Allowed formats: {', '.join(sorted(ALLOWED_IMAGE_FORMATS))}."
                        ),
                    )

                width, height = img.size
                if width <= 0 or height <= 0:
                    raise HTTPException(
                        status_code=400,
                        detail="Image has invalid dimensions.",
                    )
                if width > MAX_IMAGE_DIMENSION or height > MAX_IMAGE_DIMENSION:
                    raise HTTPException(
                        status_code=400,
                        detail=(
                            f"Image dimensions ({width}x{height}) exceed the maximum "
                            f"allowed size of {MAX_IMAGE_DIMENSION}x{MAX_IMAGE_DIMENSION} pixels."
                        ),
                    )
                if width * height > MAX_IMAGE_PIXELS:
                    raise HTTPException(
                        status_code=400,
                        detail=(
                            f"Image pixel count ({width * height:,}) exceeds the maximum "
                            f"allowed limit of {MAX_IMAGE_PIXELS:,} pixels."
                        ),
                    )

                img.load()
                rgb_copy = img.convert("RGB")
                return rgb_copy, width, height
    except HTTPException:
        raise
    except (Image.DecompressionBombError, Image.DecompressionBombWarning) as exc:
        logger.warning("Rejected potential decompression-bomb image: %s", exc)
        raise HTTPException(
            status_code=400,
            detail="Image rejected because its decoded size exceeds safe processing limits.",
        ) from exc
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        logger.warning("Rejected invalid image upload: %s", exc)
        raise HTTPException(
            status_code=400,
            detail="Invalid, unsupported, or corrupted image file.",
        ) from exc


def _save_preview_image(
    image: Image.Image, record_id: int, uploads_dir: Path
) -> str:
    """Save a bounded JPEG preview of the uploaded fundus image for history recall."""
    uploads_dir.mkdir(parents=True, exist_ok=True)
    preview = image.copy()
    preview.thumbnail((640, 640), Image.Resampling.BILINEAR)
    filename = f"screening_{record_id}.jpg"
    preview.save(uploads_dir / filename, format="JPEG", quality=88)
    return filename


def create_app(
    model_path: Path = MODEL_PATH,
    db_path: Path = DB_PATH,
    uploads_dir: Optional[Path] = None,
) -> FastAPI:
    """Create and configure the OptiScan DR-only FastAPI application."""
    model_service = DRModelService(model_path=model_path)
    resolved_uploads_dir = (
        Path(uploads_dir) if uploads_dir is not None else Path(db_path).parent / "uploads"
    )

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        init_db(db_path)
        model_service.load()
        yield

    application = FastAPI(
        title=APP_NAME,
        version=APP_VERSION,
        description=(
            "OptiScan educational Diabetic Retinopathy screening API backed by a "
            "PyTorch CNN trained on retinal fundus images."
        ),
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=get_cors_origins(),
        allow_credentials=True,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type", "Accept", "Authorization"],
    )

    application.state.model_service = model_service
    application.state.db_path = db_path
    application.state.uploads_dir = resolved_uploads_dir

    @application.get("/health", response_model=HealthResponse, tags=["System"])
    async def health_check() -> HealthResponse:
        """Report backend status and whether dr_cnn_model.pth is loaded."""
        model_service.ensure_loaded()
        return HealthResponse(
            status="ok",
            app_name=APP_NAME,
            version=APP_VERSION,
            model_loaded=model_service.model_loaded,
            model_path=str(model_service.model_path),
            device=model_service.device.type,
            classes=CLASS_NAMES,
            message=model_service.status_message,
            error=model_service.error_message,
        )

    @application.post("/predict", response_model=PredictionRecord, tags=["Inference"])
    async def predict_retinal_image(
        file: UploadFile = File(...),
    ) -> PredictionRecord:
        """Validate an uploaded fundus image, run DR CNN inference, and save history."""
        if not model_service.ensure_loaded():
            raise HTTPException(
                status_code=503,
                detail={
                    "code": "MODEL_NOT_READY",
                    "message": model_service.status_message,
                    "expected_path": "backend/models/dr_cnn_model.pth",
                    "error": model_service.error_message,
                },
            )

        filename = Path(file.filename or "uploaded_image").name
        suffix = Path(filename).suffix.lower()
        if suffix and suffix not in ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=400,
                detail=(
                    f"Unsupported image format '{suffix}'. "
                    f"Allowed formats: {', '.join(sorted(ALLOWED_EXTENSIONS))}."
                ),
            )

        raw_bytes = await _read_upload_bounded(file, MAX_FILE_SIZE_BYTES)
        if not raw_bytes:
            raise HTTPException(status_code=400, detail="Uploaded file is empty.")

        rgb_copy, width, height = _decode_and_validate_image(raw_bytes)

        try:
            result = model_service.predict(rgb_copy)
        except ModelNotReadyError as exc:
            raise HTTPException(
                status_code=503,
                detail={
                    "code": "MODEL_NOT_READY",
                    "message": str(exc),
                    "expected_path": "backend/models/dr_cnn_model.pth",
                },
            ) from exc

        try:
            record = insert_prediction(
                filename=filename,
                predicted_class=result.predicted_class,
                confidence=result.confidence,
                probabilities=result.probabilities,
                image_width=width,
                image_height=height,
                db_path=db_path,
            )
            try:
                stored_name = _save_preview_image(
                    rgb_copy, record["id"], resolved_uploads_dir
                )
                record = (
                    update_stored_image_name(record["id"], stored_name, db_path=db_path)
                    or record
                )
            except Exception:
                # Avoid leaving an orphaned DB row pointing to a missing preview image.
                delete_prediction(record["id"], db_path=db_path)
                raise
        except sqlite3.Error as exc:
            logger.exception("Database error while saving prediction: %s", exc)
            raise HTTPException(
                status_code=500,
                detail="Database error occurred while saving prediction history.",
            ) from exc

        record.pop("stored_image_name", None)
        return PredictionRecord(**record, disclaimer=DISCLAIMER_TEXT)

    @application.get("/history", response_model=HistoryResponse, tags=["History"])
    async def get_history(
        limit: int = Query(default=100, ge=1, le=500),
        offset: int = Query(default=0, ge=0),
    ) -> HistoryResponse:
        """List stored DR prediction records and summary statistics."""
        try:
            data = list_predictions(limit=limit, offset=offset, db_path=db_path)
        except sqlite3.Error as exc:
            logger.exception("Database error while listing predictions: %s", exc)
            raise HTTPException(
                status_code=500,
                detail="Database error occurred while retrieving prediction history.",
            ) from exc

        items = []
        for item in data["items"]:
            item.pop("stored_image_name", None)
            items.append(PredictionRecord(**item, disclaimer=DISCLAIMER_TEXT))

        return HistoryResponse(
            total=data["total"],
            class_distribution=data["class_distribution"],
            average_confidence=data["average_confidence"],
            items=items,
        )

    @application.get(
        "/history/{record_id}",
        response_model=PredictionRecord,
        tags=["History"],
    )
    async def get_history_record(record_id: int) -> PredictionRecord:
        """Retrieve a single DR prediction record by ID."""
        try:
            record = get_prediction_by_id(record_id, db_path=db_path)
        except sqlite3.Error as exc:
            logger.exception("Database error while fetching record #%s: %s", record_id, exc)
            raise HTTPException(
                status_code=500,
                detail="Database error occurred while retrieving the prediction record.",
            ) from exc

        if record is None:
            raise HTTPException(
                status_code=404,
                detail=f"Prediction record #{record_id} was not found.",
            )
        record.pop("stored_image_name", None)
        return PredictionRecord(**record, disclaimer=DISCLAIMER_TEXT)

    @application.get("/history/{record_id}/image", tags=["History"])
    async def get_history_image(record_id: int):
        """Serve the stored preview image for a historical screening record."""
        try:
            record = get_prediction_by_id(record_id, db_path=db_path)
        except sqlite3.Error as exc:
            logger.exception(
                "Database error while fetching image metadata for #%s: %s", record_id, exc
            )
            raise HTTPException(
                status_code=500,
                detail="Database error occurred while retrieving the stored image.",
            ) from exc

        if record is None or not record.get("stored_image_name"):
            raise HTTPException(
                status_code=404,
                detail=f"Stored retinal image for record #{record_id} was not found.",
            )

        safe_name = Path(record["stored_image_name"]).name
        base_dir = resolved_uploads_dir.resolve()
        image_path = (base_dir / safe_name).resolve()
        if not image_path.is_relative_to(base_dir) or not image_path.is_file():
            raise HTTPException(
                status_code=404,
                detail=f"Image file for record #{record_id} is missing on disk.",
            )
        return FileResponse(
            image_path,
            media_type="image/jpeg",
            headers={"X-Content-Type-Options": "nosniff"},
        )

    return application


app = create_app()
