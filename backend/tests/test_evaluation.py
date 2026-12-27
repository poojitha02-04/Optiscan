"""Unit tests for the standalone OptiScan evaluation metric calculations."""

import pytest

from app.config import CLASS_NAMES
from evaluate import compute_classification_metrics


def test_compute_classification_metrics_perfect_predictions() -> None:
    y_true = [0, 1, 2, 3, 4, 2]
    y_pred = [0, 1, 2, 3, 4, 2]
    result = compute_classification_metrics(y_true, y_pred, CLASS_NAMES)

    assert result["total_samples"] == 6
    assert result["accuracy"] == 1.0
    assert result["macro_precision"] == 1.0
    assert result["macro_recall_sensitivity"] == 1.0
    assert result["macro_specificity"] == 1.0
    assert result["macro_f1"] == 1.0
    assert result["confusion_matrix"] == [
        [1, 0, 0, 0, 0],
        [0, 1, 0, 0, 0],
        [0, 0, 2, 0, 0],
        [0, 0, 0, 1, 0],
        [0, 0, 0, 0, 1],
    ]


def test_compute_classification_metrics_mixed_and_zero_support() -> None:
    # Only classes 0, 1, 2 appear; classes 3 and 4 have zero support.
    y_true = [0, 0, 1, 2]
    y_pred = [0, 1, 1, 2]
    result = compute_classification_metrics(y_true, y_pred, CLASS_NAMES)

    assert result["accuracy"] == 0.75
    assert result["per_class"]["Mild"]["recall_sensitivity"] == 0.5
    assert result["per_class"]["Mild"]["specificity"] == 1.0
    assert result["per_class"]["Moderate"]["precision"] == 0.5
    assert result["per_class"]["Moderate"]["recall_sensitivity"] == 1.0
    assert result["per_class"]["Moderate"]["specificity"] == pytest.approx(2 / 3, abs=1e-5)
    assert result["per_class"]["Proliferate_DR"]["support"] == 0
    assert result["per_class"]["Proliferate_DR"]["recall_sensitivity"] is None
    assert result["per_class"]["Proliferate_DR"]["f1_score"] is None


def test_compute_classification_metrics_rejects_invalid_inputs() -> None:
    with pytest.raises(ValueError):
        compute_classification_metrics([], [], CLASS_NAMES)
    with pytest.raises(ValueError):
        compute_classification_metrics([0, 1], [0], CLASS_NAMES)
    with pytest.raises(ValueError):
        compute_classification_metrics([0], [99], CLASS_NAMES)
