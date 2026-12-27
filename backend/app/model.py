"""PyTorch CNN architecture, preprocessing, and inference service for OptiScan."""

from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass
import os
from pathlib import Path
import threading
from typing import Dict, Mapping, Optional

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")

import numpy as np
from PIL import Image
import torch
import torch.nn as nn

from app.config import CLASS_NAMES, IMAGE_SIZE, MODEL_PATH

torch.set_num_threads(1)
try:
    torch.set_num_interop_threads(1)
except RuntimeError:
    # Inter-op threads cannot be changed once PyTorch parallel work has started.
    pass

# Explicitly supported wrapper keys in serialized checkpoint dictionaries
KNOWN_CHECKPOINT_KEYS: tuple[str, ...] = ("model_state_dict", "state_dict")
# Explicitly supported DataParallel/DDP key prefix
MODULE_PREFIX = "module."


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


def _extract_raw_state_dict(loaded_obj: object) -> Mapping[str, object]:
    """Extract a state_dict mapping from explicitly supported safe checkpoint formats.

    Supported formats (loaded with weights_only=True):
    - Raw state_dict mapping ({param_name: tensor})
    - Checkpoint dictionary containing 'model_state_dict' or 'state_dict'
    """
    if not isinstance(loaded_obj, Mapping):
        raise ValueError(
            f"Unsupported checkpoint format ({type(loaded_obj).__name__}). "
            "Expected a PyTorch state_dict mapping loaded with weights_only=True."
        )

    for key in KNOWN_CHECKPOINT_KEYS:
        if key in loaded_obj:
            nested = loaded_obj[key]
            if not isinstance(nested, Mapping):
                raise ValueError(
                    f"Checkpoint key '{key}' must contain a state_dict mapping, "
                    f"got {type(nested).__name__}."
                )
            return nested

    return loaded_obj


def _align_state_dict(
    model: RetinalDRCNN, raw_state_dict: Mapping[str, object]
) -> OrderedDict[str, torch.Tensor]:
    """Strictly validate checkpoint keys, tensor types, shapes, and finiteness.

    Does NOT perform unsafe positional key matching. The only normalized prefix
    is the standard PyTorch DataParallel/DDP 'module.' prefix.
    """
    expected_sd = model.state_dict()
    expected_keys = list(expected_sd.keys())
    expected_key_set = set(expected_keys)

    cleaned: dict[str, torch.Tensor] = {}
    for raw_key, value in raw_state_dict.items():
        if not isinstance(raw_key, str):
            raise ValueError(
                f"Invalid checkpoint parameter key type: {type(raw_key).__name__}."
            )
        if not isinstance(value, torch.Tensor):
            raise ValueError(
                f"Checkpoint entry '{raw_key}' must be a torch.Tensor, "
                f"got {type(value).__name__}."
            )

        normalized_key = (
            raw_key[len(MODULE_PREFIX) :]
            if raw_key.startswith(MODULE_PREFIX)
            else raw_key
        )
        if normalized_key in cleaned:
            raise ValueError(
                f"Duplicate parameter key '{normalized_key}' detected after "
                f"stripping '{MODULE_PREFIX}' prefix."
            )
        cleaned[normalized_key] = value

    actual_key_set = set(cleaned.keys())
    if actual_key_set != expected_key_set:
        missing = sorted(expected_key_set - actual_key_set)
        unexpected = sorted(actual_key_set - expected_key_set)
        details: list[str] = []
        if missing:
            details.append(f"missing keys: {missing}")
        if unexpected:
            details.append(f"unexpected keys: {unexpected}")
        raise ValueError(
            "Checkpoint state_dict keys do not match RetinalDRCNN ("
            + "; ".join(details)
            + "). Unsafe positional matching is disabled."
        )

    validated: OrderedDict[str, torch.Tensor] = OrderedDict()
    for key in expected_keys:
        tensor = cleaned[key]
        expected_tensor = expected_sd[key]
        if tuple(tensor.shape) != tuple(expected_tensor.shape):
            raise ValueError(
                f"Shape mismatch for parameter '{key}': "
                f"expected {tuple(expected_tensor.shape)}, got {tuple(tensor.shape)}."
            )
        if not tensor.is_floating_point():
            raise ValueError(
                f"Dtype mismatch for parameter '{key}': "
                f"expected floating-point tensor, got {tensor.dtype}."
            )
        if not bool(torch.isfinite(tensor).all().item()):
            raise ValueError(
                f"Invalid non-finite (NaN/Inf) weights detected in parameter '{key}'."
            )
        validated[key] = tensor

    return validated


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
        """Load the trained PyTorch state_dict safely using weights_only=True."""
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
                loaded_obj = torch.load(
                    self.model_path,
                    map_location=self.device,
                    weights_only=True,
                )

                raw_state_dict = _extract_raw_state_dict(loaded_obj)
                model = RetinalDRCNN(num_classes=len(CLASS_NAMES))
                validated_state_dict = _align_state_dict(model, raw_state_dict)
                model.load_state_dict(validated_state_dict, strict=True)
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
