"""FastAPI entry point and Diabetic Retinopathy API routes for G-Eye."""

from __future__ import annotations

from contextlib import asynccontextmanager
import io
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from PIL import Image, UnidentifiedImageError

from app.config import (
    ALLOWED_EXTENSIONS,
    APP_NAME,
    APP_VERSION,
    CLASS_NAMES,
    DB_PATH,
    DISCLAIMER_TEXT,
    MAX_FILE_SIZE_BYTES,
    MODEL_PATH,
)
from app.database import (
    get_prediction_by_id,
    init_db,
    insert_prediction,
    list_predictions,
    update_stored_image_name,
)
from app.model import DRModelService, ModelNotReadyError
from app.schemas import HealthResponse, HistoryResponse, PredictionRecord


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
    """Create and configure the DR-only FastAPI application."""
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
            "Educational Diabetic Retinopathy screening API backed by a PyTorch CNN "
            "trained on retinal fundus images."
        ),
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://localhost:3000",
            "http://127.0.0.1:3000",
	    "https://optiscan-sigma.vercel.app",
	    "https://optiscan-ryde.vercel.app",
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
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

        raw_bytes = await file.read()
        if not raw_bytes:
            raise HTTPException(status_code=400, detail="Uploaded file is empty.")

        if len(raw_bytes) > MAX_FILE_SIZE_BYTES:
            raise HTTPException(
                status_code=400,
                detail="Image exceeds the 15 MB maximum upload size.",
            )

        try:
            with Image.open(io.BytesIO(raw_bytes)) as img:
                img.load()
                width, height = img.size
                rgb_copy = img.convert("RGB")
        except (UnidentifiedImageError, OSError, ValueError) as exc:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid or corrupted image file: {exc}",
            ) from exc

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

        record = insert_prediction(
            filename=filename,
            predicted_class=result.predicted_class,
            confidence=result.confidence,
            probabilities=result.probabilities,
            image_width=width,
            image_height=height,
            db_path=db_path,
        )

        stored_name = _save_preview_image(rgb_copy, record["id"], resolved_uploads_dir)
        record = update_stored_image_name(record["id"], stored_name, db_path=db_path) or record
        record.pop("stored_image_name", None)

        return PredictionRecord(**record, disclaimer=DISCLAIMER_TEXT)

    @application.get("/history", response_model=HistoryResponse, tags=["History"])
    async def get_history(
        limit: int = Query(default=100, ge=1, le=500),
        offset: int = Query(default=0, ge=0),
    ) -> HistoryResponse:
        """List stored DR prediction records and summary statistics."""
        data = list_predictions(limit=limit, offset=offset, db_path=db_path)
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
        record = get_prediction_by_id(record_id, db_path=db_path)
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
        record = get_prediction_by_id(record_id, db_path=db_path)
        if record is None or not record.get("stored_image_name"):
            raise HTTPException(
                status_code=404,
                detail=f"Stored retinal image for record #{record_id} was not found.",
            )

        safe_name = Path(record["stored_image_name"]).name
        image_path = resolved_uploads_dir / safe_name
        if not image_path.exists():
            raise HTTPException(
                status_code=404,
                detail=f"Image file for record #{record_id} is missing on disk.",
            )
        return FileResponse(image_path, media_type="image/jpeg")

    return application


app = create_app()
