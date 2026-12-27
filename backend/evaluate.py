"""Standalone evaluation pipeline for OptiScan Diabetic Retinopathy CNN.

This script is intentionally separate from normal FastAPI inference. It evaluates
a trained checkpoint on an independent labeled test directory organized as:

    <data_dir>/
        Mild/
        Moderate/
        No_DR/
        Proliferate_DR/
        Severe/

No metrics are fabricated: if a class has zero samples or no test directory is
supplied, the script reports that explicitly.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
from PIL import Image

from app.config import ALLOWED_EXTENSIONS, CLASS_NAMES, MAX_IMAGE_PIXELS, MODEL_PATH
from app.model import DRModelService

Image.MAX_IMAGE_PIXELS = MAX_IMAGE_PIXELS


def compute_classification_metrics(
    y_true: Sequence[int],
    y_pred: Sequence[int],
    class_names: Sequence[str] = CLASS_NAMES,
) -> Dict[str, Any]:
    """Compute confusion matrix and clinically relevant classification metrics.

    Metrics returned:
    - accuracy: overall fraction of correct predictions
    - macro_precision: unweighted mean of per-class precision (defined classes)
<<<<<<< HEAD
    - macro_recall: unweighted mean of per-class recall / sensitivity
    - macro_f1: unweighted mean of per-class F1-score
    - macro_specificity: unweighted mean of per-class specificity
=======
    - macro_recall_sensitivity: unweighted mean of per-class recall / sensitivity
    - macro_specificity: unweighted mean of per-class specificity
    - macro_f1: unweighted mean of per-class F1-score
>>>>>>> 098f993 (Improve OptiScan backend and frontend)
    - confusion_matrix: rows=true class, cols=predicted class
    - per_class: dict of precision, recall (sensitivity), specificity, f1, support
    """
    if len(y_true) != len(y_pred):
        raise ValueError("y_true and y_pred must have the same length.")
    if len(y_true) == 0:
        raise ValueError("Cannot compute metrics on an empty evaluation set.")

    num_classes = len(class_names)
    cm = np.zeros((num_classes, num_classes), dtype=np.int64)
    for t, p in zip(y_true, y_pred):
        if not (0 <= t < num_classes and 0 <= p < num_classes):
            raise ValueError(
                f"Label index out of range [0, {num_classes - 1}]: true={t}, pred={p}."
            )
        cm[t, p] += 1

    total = int(cm.sum())
    accuracy = float(np.trace(cm) / total) if total > 0 else 0.0

    per_class: Dict[str, Dict[str, Optional[float] | int]] = {}
    precisions: List[float] = []
    recalls: List[float] = []
    specificities: List[float] = []
    f1s: List[float] = []

    for idx, name in enumerate(class_names):
        tp = int(cm[idx, idx])
        fp = int(cm[:, idx].sum() - tp)
        fn = int(cm[idx, :].sum() - tp)
        tn = int(total - tp - fp - fn)
        support = int(cm[idx, :].sum())

        precision: Optional[float] = tp / (tp + fp) if (tp + fp) > 0 else None
        recall: Optional[float] = tp / (tp + fn) if (tp + fn) > 0 else None
        specificity: Optional[float] = tn / (tn + fp) if (tn + fp) > 0 else None
        if precision is not None and recall is not None and (precision + recall) > 0:
            f1: Optional[float] = 2.0 * precision * recall / (precision + recall)
        elif precision is not None and recall is not None:
            f1 = 0.0
        else:
            f1 = None

        if precision is not None:
            precisions.append(precision)
        if recall is not None:
            recalls.append(recall)
        if specificity is not None:
            specificities.append(specificity)
        if f1 is not None:
            f1s.append(f1)

        per_class[name] = {
            "support": support,
            "tp": tp,
            "fp": fp,
            "fn": fn,
            "tn": tn,
            "precision": round(precision, 6) if precision is not None else None,
            "recall_sensitivity": round(recall, 6) if recall is not None else None,
            "specificity": round(specificity, 6) if specificity is not None else None,
            "f1_score": round(f1, 6) if f1 is not None else None,
        }

    return {
        "total_samples": total,
        "class_names": list(class_names),
        "accuracy": round(accuracy, 6),
        "macro_precision": round(float(np.mean(precisions)), 6) if precisions else None,
        "macro_recall_sensitivity": round(float(np.mean(recalls)), 6) if recalls else None,
        "macro_specificity": (
            round(float(np.mean(specificities)), 6) if specificities else None
        ),
        "macro_f1": round(float(np.mean(f1s)), 6) if f1s else None,
        "confusion_matrix": cm.tolist(),
        "per_class": per_class,
    }


def collect_labeled_images(
    data_dir: Path, class_names: Sequence[str] = CLASS_NAMES
) -> List[Tuple[Path, int]]:
    """Discover labeled test images organized as <data_dir>/<class_name>/*."""
    samples: List[Tuple[Path, int]] = []
    for class_idx, class_name in enumerate(class_names):
        class_dir = data_dir / class_name
        if not class_dir.is_dir():
            continue
        for file_path in sorted(class_dir.rglob("*")):
            if file_path.is_file() and file_path.suffix.lower() in ALLOWED_EXTENSIONS:
                samples.append((file_path, class_idx))
    return samples


def evaluate_directory(
    data_dir: Path, model_path: Path = MODEL_PATH
) -> Dict[str, Any]:
    """Run deterministic inference across an independent labeled test directory."""
    if not data_dir.is_dir():
        raise FileNotFoundError(f"Evaluation dataset directory not found: {data_dir}")

    samples = collect_labeled_images(data_dir, CLASS_NAMES)
    if not samples:
        raise ValueError(
            f"No supported image files found under '{data_dir}'. Expected class "
            f"subdirectories: {', '.join(CLASS_NAMES)}."
        )

    service = DRModelService(model_path=model_path)
    if not service.load():
        raise RuntimeError(service.status_message)

    class_to_idx = {name: idx for idx, name in enumerate(CLASS_NAMES)}
    y_true: List[int] = []
    y_pred: List[int] = []
    skipped_files: List[str] = []

    for image_path, true_idx in samples:
        try:
            with Image.open(image_path) as img:
                rgb_img = img.convert("RGB")
                result = service.predict(rgb_img)
        except Exception as exc:
            skipped_files.append(f"{image_path}: {exc}")
            continue
        y_true.append(true_idx)
        y_pred.append(class_to_idx[result.predicted_class])

    if not y_true:
        raise ValueError("All discovered image files failed to load or decode.")

    metrics = compute_classification_metrics(y_true, y_pred, CLASS_NAMES)
    metrics["model_path"] = str(model_path)
    metrics["data_dir"] = str(data_dir)
    metrics["device"] = service.device.type
    metrics["skipped_files"] = skipped_files
    return metrics


def _format_metric(val: Optional[float]) -> str:
    return f"{val:.4f}" if val is not None else "N/A"


def print_report(report: Dict[str, Any]) -> None:
    """Print a readable summary table of evaluation results."""
    print("OptiScan Model Evaluation Report")
    print("=" * 68)
    print(f"Model:          {report['model_path']}")
    print(f"Dataset:        {report['data_dir']}")
    print(f"Device:         {report['device']}")
    print(f"Total Samples:  {report['total_samples']}")
    print(f"Skipped Files:  {len(report.get('skipped_files', []))}")
    print("-" * 68)
    print(f"Accuracy:                   {_format_metric(report['accuracy'])}")
    print(f"Macro Precision:            {_format_metric(report['macro_precision'])}")
    print(f"Macro Recall (Sensitivity): {_format_metric(report['macro_recall_sensitivity'])}")
    print(f"Macro Specificity:          {_format_metric(report['macro_specificity'])}")
    print(f"Macro F1-Score:             {_format_metric(report['macro_f1'])}")
    print("-" * 68)
    print(
        f"{'Class':<16} {'Support':>7} {'Prec':>8} {'Sens':>8} {'Spec':>8} {'F1':>8}"
    )
    for name in report["class_names"]:
        m = report["per_class"][name]
        print(
            f"{name:<16} {m['support']:>7} "
            f"{_format_metric(m['precision']):>8} "
            f"{_format_metric(m['recall_sensitivity']):>8} "
            f"{_format_metric(m['specificity']):>8} "
            f"{_format_metric(m['f1_score']):>8}"
        )
    print("-" * 68)
    print("Confusion Matrix (rows = true label, cols = predicted label):")
    header = " " * 16 + " ".join(f"{c[:6]:>7}" for c in report["class_names"])
    print(header)
    for name, row in zip(report["class_names"], report["confusion_matrix"]):
        print(f"{name:<16}" + " ".join(f"{val:>7}" for val in row))


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Evaluate OptiScan dr_cnn_model.pth on an independent labeled test set."
        )
    )
    parser.add_argument(
        "--data-dir",
        type=Path,
        required=True,
        help="Path to test directory with class subfolders (Mild, Moderate, No_DR, Proliferate_DR, Severe).",
    )
    parser.add_argument(
        "--model-path",
        type=Path,
        default=MODEL_PATH,
        help=f"Path to PyTorch model checkpoint (default: {MODEL_PATH}).",
    )
    parser.add_argument(
        "--output-json",
        type=Path,
        default=None,
        help="Optional path to save full JSON metrics report.",
    )
    args = parser.parse_args(argv)

    report = evaluate_directory(args.data_dir, args.model_path)
    print_report(report)

    if args.output_json is not None:
        args.output_json.parent.mkdir(parents=True, exist_ok=True)
        args.output_json.write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(f"\nSaved JSON report to: {args.output_json}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
