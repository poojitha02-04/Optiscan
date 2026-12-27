"""Tests for OptiScan Diabetic Retinopathy FastAPI endpoints, PyTorch CNN loading, image security, and SQLite history."""

import io
from pathlib import Path
import sqlite3

from fastapi.testclient import TestClient
from PIL import Image
import pytest
import torch

from app.config import CLASS_NAMES, MAX_FILE_SIZE_BYTES, MAX_IMAGE_DIMENSION
from app.database import init_db, insert_prediction, list_predictions
from app.main import create_app
from app.model import DRModelService, RetinalDRCNN, preprocess_fundus_image


def _make_png_bytes(width: int = 256, height: int = 256, mode: str = "RGB") -> bytes:
    img = Image.new(mode, (width, height), color=(180, 60, 40) if mode == "RGB" else 128)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _make_gif_bytes() -> bytes:
    img = Image.new("RGB", (64, 64), color=(100, 100, 100))
    buf = io.BytesIO()
    img.save(buf, format="GIF")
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
        assert "OptiScan" in data["app_name"]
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


@pytest.mark.parametrize("wrap_key", [None, "state_dict", "model_state_dict", "module_prefix"])
def test_predict_and_history_end_to_end(tmp_path: Path, wrap_key: str | None) -> None:
    model_file = tmp_path / "dr_cnn_model.pth"
    test_db = tmp_path / "test.db"

    model = RetinalDRCNN()
    sd = model.state_dict()
    if wrap_key == "module_prefix":
        payload = {f"module.{k}": v for k, v in sd.items()}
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

        # Empty file rejected
        empty_file = client.post(
            "/predict",
            files={"file": ("empty.png", b"", "image/png")},
        )
        assert empty_file.status_code == 400

        # Disallowed format disguised with .png extension rejected
        fake_png = client.post(
            "/predict",
            files={"file": ("renamed.png", _make_gif_bytes(), "image/png")},
        )
        assert fake_png.status_code == 400

        # Corrupted PNG rejected without leaking internal parser exception details
        bad_img = client.post(
            "/predict",
            files={"file": ("corrupt.png", b"not actually png bytes", "image/png")},
        )
        assert bad_img.status_code == 400
        assert "corrupted" in bad_img.json()["detail"].lower()

        # Oversized upload rejected with 413
        oversized = client.post(
            "/predict",
            files={
                "file": (
                    "huge.png",
                    b"\x89PNG" + b"\x00" * MAX_FILE_SIZE_BYTES,
                    "image/png",
                )
            },
        )
        assert oversized.status_code == 413

        # Oversized image dimensions rejected before full decode
        wide_png = _make_png_bytes(width=MAX_IMAGE_DIMENSION + 1, height=16)
        too_wide = client.post(
            "/predict",
            files={"file": ("too_wide.png", wide_png, "image/png")},
        )
        assert too_wide.status_code == 400
        assert "dimensions" in too_wide.json()["detail"].lower()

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
        assert "OptiScan" in pred["disclaimer"]

        # Stored image preview with nosniff security header
        img_resp = client.get(f"/history/{pred['id']}/image")
        assert img_resp.status_code == 200
        assert img_resp.headers["content-type"] == "image/jpeg"
        assert img_resp.headers.get("x-content-type-options") == "nosniff"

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


def test_invalid_checkpoints_are_rejected(tmp_path: Path) -> None:
    base_sd = RetinalDRCNN().state_dict()

    # 1. Renamed keys must NOT be accepted via positional matching
    renamed_path = tmp_path / "renamed.pth"
    renamed_sd = {k.replace("features.", "f_"): v for k, v in base_sd.items()}
    torch.save(renamed_sd, renamed_path)
    svc_renamed = DRModelService(model_path=renamed_path)
    assert svc_renamed.load() is False
    assert "do not match" in (svc_renamed.error_message or "")

    # 2. Missing key must fail
    missing_path = tmp_path / "missing.pth"
    missing_sd = {k: v for k, v in base_sd.items() if k != "classifier.4.bias"}
    torch.save(missing_sd, missing_path)
    svc_missing = DRModelService(model_path=missing_path)
    assert svc_missing.load() is False
    assert "missing keys" in (svc_missing.error_message or "")

    # 3. Shape mismatch must fail
    bad_shape_path = tmp_path / "bad_shape.pth"
    bad_shape_sd = dict(base_sd)
    bad_shape_sd["classifier.4.bias"] = torch.zeros(3)
    torch.save(bad_shape_sd, bad_shape_path)
    svc_shape = DRModelService(model_path=bad_shape_path)
    assert svc_shape.load() is False
    assert "Shape mismatch" in (svc_shape.error_message or "")

    # 4. NaN weights must fail
    nan_path = tmp_path / "nan.pth"
    nan_sd = {k: v.clone() for k, v in base_sd.items()}
    nan_sd["classifier.4.bias"][0] = float("nan")
    torch.save(nan_sd, nan_path)
    svc_nan = DRModelService(model_path=nan_path)
    assert svc_nan.load() is False
    assert "non-finite" in (svc_nan.error_message or "")

    # 5. Non-dict checkpoint payload must fail
    bad_type_path = tmp_path / "bad_type.pth"
    torch.save([1, 2, 3], bad_type_path)
    svc_type = DRModelService(model_path=bad_type_path)
    assert svc_type.load() is False
    assert "Unsupported checkpoint format" in (svc_type.error_message or "")


def test_real_dr_checkpoint_loads_strictly() -> None:
    real_model_path = Path(__file__).resolve().parent.parent / "models" / "dr_cnn_model.pth"
    if not real_model_path.exists():
        pytest.skip("Real dr_cnn_model.pth checkpoint not present.")

    svc = DRModelService(model_path=real_model_path)
    assert svc.load() is True, svc.error_message
    sample = Image.new("RGB", (256, 256), color=(140, 70, 50))
    result = svc.predict(sample)
    assert result.predicted_class in CLASS_NAMES
    assert 0.0 <= result.confidence <= 1.0
    assert abs(sum(result.probabilities.values()) - 1.0) < 1e-4


def test_sqlite_indexes_wal_and_legacy_label_normalization(tmp_path: Path) -> None:
    db_path = tmp_path / "optiscan_test.db"
    init_db(db_path)

    conn = sqlite3.connect(str(db_path))
    try:
        journal_mode = conn.execute("PRAGMA journal_mode").fetchone()[0]
        assert journal_mode.lower() == "wal"
        indexes = {
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='index'"
            ).fetchall()
        }
        assert "idx_predictions_created_at" in indexes
        assert "idx_predictions_predicted_class" in indexes
    finally:
        conn.close()

    # Legacy non-DR label should still normalize to argmax DR class
    probs = {
        "Mild": 0.05,
        "Moderate": 0.10,
        "No_DR": 0.70,
        "Proliferate_DR": 0.05,
        "Severe": 0.10,
    }
    insert_prediction(
        filename="legacy.jpg",
        predicted_class="Not Evaluated",
        confidence=0.0,
        probabilities=probs,
        db_path=db_path,
    )
    history = list_predictions(db_path=db_path)
    assert history["total"] == 1
    assert history["items"][0]["predicted_class"] == "No_DR"
    assert abs(history["items"][0]["confidence"] - 0.70) < 1e-6
    assert history["class_distribution"]["No_DR"] == 1
