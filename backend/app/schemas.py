"""Pydantic schemas for OptiScan Diabetic Retinopathy FastAPI endpoints."""

from typing import Dict, List, Optional
from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    """Response schema for GET /health."""

    status: str = Field(..., description="Service health status ('ok')")
    app_name: str
    version: str
    model_loaded: bool
    model_path: str
    device: str
    classes: List[str]
    message: str
    error: Optional[str] = None


class PredictionRecord(BaseModel):
    """Response schema for a single Diabetic Retinopathy screening record."""

    id: int
    filename: str
    predicted_class: str
    confidence: float = Field(..., ge=0.0, le=1.0)
    probabilities: Dict[str, float]
    image_width: Optional[int] = None
    image_height: Optional[int] = None
    image_url: Optional[str] = None
    created_at: str
    disclaimer: str


class HistoryResponse(BaseModel):
    """Response schema for GET /history."""

    total: int
    class_distribution: Dict[str, int]
    average_confidence: float
    items: List[PredictionRecord]
