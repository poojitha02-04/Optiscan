"""Tests for G-Eye Diabetic Retinopathy FastAPI endpoints, PyTorch CNN loading, and SQLite history."""

import io
from pathlib import Path

from fastapi.testclient import TestClient
from PIL import Image
import pytest
import torch

from app.config import CLASS_NAMES
from app.main import create_app
from app.model import RetinalDRCNN, preprocess_fundus_image


def _make_png_bytes(width: int = 256, height: int = 256, mode: str = "RGB") -> bytes:
    img = Image.new(mode, (width, height), color=(180, 60, 40) if mode == "RGB" else 128)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_missing_model_returns_setup_message_without_fake_prediction(tmp_path: Path) -> None:
    missing_model = tmp_path / "dr_cnn_model.pth"
    test_db = tmp_path / "test.db"
    app = create_app(model_path=missing_model, db_path=test_db)

    with TestClient(app) as client:
        health = client.get("/health")
        assert health.status_code == 200
        data = health.json()
        assert data["model_loaded"] is False
        assert "dr_cnn_model.pth" in data["message"]

        resp = client.post(
            "/predict",
            files={"file": ("fundus.png", _make_png_bytes(), "image/png")},
        )
        assert resp.status_code == 503
        detail = resp.json()["detail"]
        assert detail["code"] == "MODEL_NOT_READY"


def test_preprocess_and_cnn_architecture_shapes() -> None:
    img = Image.new("RGBA", (640, 480), color=(255, 128, 0, 255))
    tensor = preprocess_fundus_image(img)
    assert tensor.shape == (1, 3, 224, 224)
    assert tensor.dtype == torch.float32
    # Pure [0, 1] range without ImageNet normalization
    assert abs(float(tensor[0, 0].mean()) - 1.0) < 1e-5
    assert abs(float(tensor[0, 1].mean()) - (128.0 / 255.0)) < 1e-3
    assert abs(float(tensor[0, 2].mean()) - 0.0) < 1e-5

    model = RetinalDRCNN()
    model.eval()
    with torch.no_grad():
        out = model(tensor)
    assert out.shape == (1, 5)


@pytest.mark.parametrize("wrap_key", [None, "state_dict", "model_state_dict", "strip_prefix"])
def test_predict_and_history_end_to_end(tmp_path: Path, wrap_key: str | None) -> None:
    model_file = tmp_path / "dr_cnn_model.pth"
    test_db = tmp_path / "test.db"

    model = RetinalDRCNN()
    sd = model.state_dict()
    if wrap_key == "strip_prefix":
        payload = {k.replace("features.", "f_"): v for k, v in sd.items()}
    elif wrap_key is not None:
        payload = {wrap_key: sd}
    else:
        payload = sd
    torch.save(payload, model_file)

    app = create_app(model_path=model_file, db_path=test_db)
    with TestClient(app) as client:
        health = client.get("/health")
        assert health.status_code == 200
        assert health.json()["model_loaded"] is True
        assert health.json()["classes"] == CLASS_NAMES

        # Legacy /diseases endpoint must not exist in DR-only app
        assert client.get("/diseases").status_code == 404

        # Invalid extension rejected
        bad_ext = client.post(
            "/predict",
            files={"file": ("notes.txt", b"not an image", "text/plain")},
        )
        assert bad_ext.status_code == 400

        # Corrupted PNG rejected
        bad_img = client.post(
            "/predict",
            files={"file": ("corrupt.png", b"not actually png bytes", "image/png")},
        )
        assert bad_img.status_code == 400

        # Valid prediction
        pred_resp = client.post(
            "/predict",
            files={"file": ("retina_sample.png", _make_png_bytes(320, 240), "image/png")},
        )
        assert pred_resp.status_code == 200
        pred = pred_resp.json()
        assert pred["filename"] == "retina_sample.png"
        assert pred["predicted_class"] in CLASS_NAMES
        assert 0.0 <= pred["confidence"] <= 1.0
        assert list(pred["probabilities"].keys()) == CLASS_NAMES
        assert abs(sum(pred["probabilities"].values()) - 1.0) < 1e-4
        assert pred["image_width"] == 320
        assert pred["image_height"] == 240

        # Stored image preview
        img_resp = client.get(f"/history/{pred['id']}/image")
        assert img_resp.status_code == 200
        assert img_resp.headers["content-type"] == "image/jpeg"

        # History list
        hist_resp = client.get("/history")
        assert hist_resp.status_code == 200
        hist = hist_resp.json()
        assert hist["total"] == 1
        assert len(hist["items"]) == 1
        assert hist["items"][0]["id"] == pred["id"]

        # History detail
        detail_resp = client.get(f"/history/{pred['id']}")
        assert detail_resp.status_code == 200
        assert detail_resp.json()["filename"] == "retina_sample.png"

        # Missing history record
        missing_resp = client.get("/history/99999")
        assert missing_resp.status_code == 404
