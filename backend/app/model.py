"""PyTorch CNN architecture, preprocessing, and inference service for Diabetic Retinopathy."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Mapping, Optional, OrderedDict
import threading

import os

os.environ["OMP_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"

import numpy as np
from PIL import Image
import torch
import torch.nn as nn

torch.set_num_threads(1)
torch.set_num_interop_threads(1)
from app.config import CLASS_NAMES, IMAGE_SIZE, MODEL_PATH


class RetinalDRCNN(nn.Module):
    """Exact CNN architecture matching dr_cnn_model.pth (features + classifier)."""

    def __init__(self, num_classes: int = len(CLASS_NAMES)) -> None:
        super().__init__()
        self.features = nn.Sequential(
            nn.Conv2d(3, 32, kernel_size=3, padding=1),
            nn.ReLU(),
            nn.MaxPool2d(2),
            nn.Conv2d(32, 64, kernel_size=3, padding=1),
            nn.ReLU(),
            nn.MaxPool2d(2),
            nn.Conv2d(64, 128, kernel_size=3, padding=1),
            nn.ReLU(),
            nn.MaxPool2d(2),
            nn.AdaptiveAvgPool2d((1, 1)),
        )
        self.classifier = nn.Sequential(
            nn.Flatten(),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(64, num_classes),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = self.features(x)
        return self.classifier(x)


@dataclass(frozen=True)
class InferenceResult:
    """Structured output returned from model inference."""

    predicted_class: str
    confidence: float
    probabilities: Dict[str, float]


class ModelNotReadyError(RuntimeError):
    """Raised when the trained model weights are missing or failed to load."""


def preprocess_fundus_image(image: Image.Image) -> torch.Tensor:
    """Preprocess a retinal fundus image exactly as during DR Kaggle training.

    Steps:
    1. Convert to 3-channel RGB.
    2. Resize to 224 x 224 using bilinear interpolation.
    3. Convert to float32 tensor in [0.0, 1.0] with shape (1, 3, 224, 224).
    """
    rgb_image = image.convert("RGB")
    resized_image = rgb_image.resize(IMAGE_SIZE, Image.Resampling.BILINEAR)
    img_array = np.asarray(resized_image, dtype=np.float32) / 255.0
    tensor = torch.from_numpy(img_array).permute(2, 0, 1).unsqueeze(0).contiguous()
    return tensor


def _extract_raw_state_dict(loaded_obj: object) -> Mapping[str, torch.Tensor]:
    """Extract a state_dict mapping from common PyTorch save formats."""
    if isinstance(loaded_obj, nn.Module):
        return loaded_obj.state_dict()

    if isinstance(loaded_obj, Mapping):
        for key in ("model_state_dict", "state_dict"):
            nested = loaded_obj.get(key)
            if isinstance(nested, Mapping):
                return nested
        return loaded_obj

    raise ValueError(
        f"Unsupported checkpoint format ({type(loaded_obj).__name__}). "
        "Expected a PyTorch state_dict."
    )


def _align_state_dict(
    model: RetinalDRCNN, raw_state_dict: Mapping[str, torch.Tensor]
) -> OrderedDict[str, torch.Tensor]:
    """Verify exact state_dict keys and shapes against RetinalDRCNN."""
    expected_sd = model.state_dict()
    expected_keys = list(expected_sd.keys())

    cleaned: dict[str, torch.Tensor] = {
        (k[7:] if k.startswith("module.") else k): v
        for k, v in raw_state_dict.items()
        if isinstance(v, torch.Tensor)
    }

    if set(cleaned.keys()) == set(expected_keys):
        for key in expected_keys:
            if tuple(cleaned[key].shape) != tuple(expected_sd[key].shape):
                raise ValueError(
                    f"Shape mismatch for parameter '{key}': "
                    f"expected {tuple(expected_sd[key].shape)}, got {tuple(cleaned[key].shape)}."
                )
        return type(expected_sd)((k, cleaned[k]) for k in expected_keys)

    raw_items = list(cleaned.items())
    if len(raw_items) != len(expected_keys):
        raise ValueError(
            f"Architecture mismatch: expected {len(expected_keys)} parameter tensors, "
            f"found {len(raw_items)} in checkpoint."
        )

    aligned = type(expected_sd)()
    for expected_key, (raw_key, tensor) in zip(expected_keys, raw_items):
        expected_shape = tuple(expected_sd[expected_key].shape)
        actual_shape = tuple(tensor.shape)
        if actual_shape != expected_shape:
            raise ValueError(
                f"Architecture mismatch at '{raw_key}' -> '{expected_key}': "
                f"expected shape {expected_shape}, got {actual_shape}."
            )
        aligned[expected_key] = tensor

    return aligned


class DRModelService:
    """Thread-safe lifecycle manager and inference runner for dr_cnn_model.pth."""

    def __init__(self, model_path: Path = MODEL_PATH) -> None:
        self.model_path = Path(model_path)
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self._lock = threading.Lock()
        self._model: Optional[RetinalDRCNN] = None
        self.model_loaded: bool = False
        self.error_message: Optional[str] = None
        self.status_message: str = "Model has not been initialized yet."

    def load(self) -> bool:
        """Load the trained PyTorch state_dict from disk into eval() mode."""
        with self._lock:
            if not self.model_path.exists():
                self._model = None
                self.model_loaded = False
                self.error_message = None
                self.status_message = (
                    f"Model file not found at '{self.model_path}'. "
                    "Please place your trained Kaggle weights file 'dr_cnn_model.pth' "
                    "inside 'backend/models/dr_cnn_model.pth' to enable inference."
                )
                return False

            try:
                try:
                    loaded_obj = torch.load(
                        self.model_path, map_location=self.device, weights_only=True
                    )
                except Exception:
                    loaded_obj = torch.load(
                        self.model_path, map_location=self.device, weights_only=False
                    )

                raw_state_dict = _extract_raw_state_dict(loaded_obj)
                model = RetinalDRCNN(num_classes=len(CLASS_NAMES))
                aligned_state_dict = _align_state_dict(model, raw_state_dict)
                model.load_state_dict(aligned_state_dict, strict=True)
                model.to(self.device)
                model.eval()

                self._model = model
                self.model_loaded = True
                self.error_message = None
                self.status_message = (
                    f"Loaded '{self.model_path.name}' successfully on {self.device.type.upper()}."
                )
                return True
            except Exception as exc:
                self._model = None
                self.model_loaded = False
                self.error_message = str(exc)
                self.status_message = (
                    f"Failed to load model '{self.model_path.name}': {exc}"
                )
                return False

    def ensure_loaded(self) -> bool:
        """Attempt lazy loading if the model file was added after server startup."""
        if self.model_loaded and self._model is not None:
            return True
        if self.model_path.exists():
            return self.load()
        return False

    def predict(self, image: Image.Image) -> InferenceResult:
        """Run deterministic CNN inference on a PIL image."""
        if not self.ensure_loaded() or self._model is None:
            raise ModelNotReadyError(self.status_message)

        input_tensor = preprocess_fundus_image(image).to(self.device)

        with self._lock:
            self._model.eval()
            with torch.no_grad():
                logits = self._model(input_tensor)
                probabilities_tensor = torch.softmax(logits, dim=1).squeeze(0).cpu()

        probs_list = [float(p) for p in probabilities_tensor.tolist()]
        predicted_idx = int(torch.argmax(probabilities_tensor).item())

        probabilities = {
            class_name: probs_list[idx] for idx, class_name in enumerate(CLASS_NAMES)
        }
        return InferenceResult(
            predicted_class=CLASS_NAMES[predicted_idx],
            confidence=probs_list[predicted_idx],
            probabilities=probabilities,
        )
