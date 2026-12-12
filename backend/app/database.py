"""SQLite persistence layer for G-Eye Diabetic Retinopathy screening history."""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
from typing import Any, Dict, List, Optional

from app.config import CLASS_NAMES, DB_PATH


def _connect(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: Path = DB_PATH) -> None:
    """Create or migrate the predictions table if it does not already exist."""
    with _connect(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS predictions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT NOT NULL,
                predicted_class TEXT NOT NULL,
                confidence REAL NOT NULL,
                probabilities_json TEXT NOT NULL,
                image_width INTEGER,
                image_height INTEGER,
                created_at TEXT NOT NULL,
                stored_image_name TEXT
            )
            """
        )
        existing_cols = {
            row["name"]
            for row in conn.execute("PRAGMA table_info(predictions)").fetchall()
        }
        if "stored_image_name" not in existing_cols:
            conn.execute("ALTER TABLE predictions ADD COLUMN stored_image_name TEXT")
        conn.commit()


def _row_to_dict(row: sqlite3.Row) -> Dict[str, Any]:
    raw_probs = json.loads(row["probabilities_json"]) if row["probabilities_json"] else {}
    # Keep only valid DR classes in canonical order
    probabilities: Dict[str, float] = {
        cls: float(raw_probs.get(cls, 0.0)) for cls in CLASS_NAMES
    }

    predicted_class = row["predicted_class"]
    confidence = float(row["confidence"])

    # Normalize any legacy non-DR label back to the argmax DR class from stored probabilities
    if predicted_class not in CLASS_NAMES and raw_probs:
        best_cls = max(CLASS_NAMES, key=lambda c: probabilities[c])
        predicted_class = best_cls
        confidence = probabilities[best_cls]

    stored_image_name = row["stored_image_name"] if "stored_image_name" in row.keys() else None

    return {
        "id": row["id"],
        "filename": row["filename"],
        "predicted_class": predicted_class,
        "confidence": confidence,
        "probabilities": probabilities,
        "image_width": row["image_width"],
        "image_height": row["image_height"],
        "image_url": f"/api/history/{row['id']}/image" if stored_image_name else None,
        "stored_image_name": stored_image_name,
        "created_at": row["created_at"],
    }


def insert_prediction(
    filename: str,
    predicted_class: str,
    confidence: float,
    probabilities: Dict[str, float],
    image_width: Optional[int] = None,
    image_height: Optional[int] = None,
    stored_image_name: Optional[str] = None,
    db_path: Path = DB_PATH,
) -> Dict[str, Any]:
    """Persist a DR prediction result and return the stored record."""
    created_at = datetime.now(timezone.utc).isoformat()
    probabilities_json = json.dumps(probabilities)

    with _connect(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO predictions (
                filename,
                predicted_class,
                confidence,
                probabilities_json,
                image_width,
                image_height,
                created_at,
                stored_image_name
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                filename,
                predicted_class,
                confidence,
                probabilities_json,
                image_width,
                image_height,
                created_at,
                stored_image_name,
            ),
        )
        conn.commit()
        record_id = cursor.lastrowid
        row = conn.execute(
            "SELECT * FROM predictions WHERE id = ?", (record_id,)
        ).fetchone()
        return _row_to_dict(row)


def update_stored_image_name(
    record_id: int, stored_image_name: str, db_path: Path = DB_PATH
) -> Optional[Dict[str, Any]]:
    """Attach the saved preview filename to a newly inserted record."""
    with _connect(db_path) as conn:
        conn.execute(
            "UPDATE predictions SET stored_image_name = ? WHERE id = ?",
            (stored_image_name, record_id),
        )
        conn.commit()
        row = conn.execute(
            "SELECT * FROM predictions WHERE id = ?", (record_id,)
        ).fetchone()
        return _row_to_dict(row) if row else None


def list_predictions(
    limit: int = 100, offset: int = 0, db_path: Path = DB_PATH
) -> Dict[str, Any]:
    """Return DR summary metrics and paginated prediction history ordered newest first."""
    with _connect(db_path) as conn:
        all_rows = conn.execute("SELECT * FROM predictions ORDER BY id DESC").fetchall()

        distribution: Dict[str, int] = {name: 0 for name in CLASS_NAMES}
        confidences: List[float] = []
        parsed_rows: List[Dict[str, Any]] = []

        for r in all_rows:
            item = _row_to_dict(r)
            if item["predicted_class"] in distribution:
                distribution[item["predicted_class"]] += 1
                confidences.append(float(item["confidence"]))
                parsed_rows.append(item)

        total = len(parsed_rows)
        avg_conf = sum(confidences) / len(confidences) if confidences else 0.0
        paged = parsed_rows[offset : offset + limit]

        return {
            "total": total,
            "class_distribution": distribution,
            "average_confidence": avg_conf,
            "items": paged,
        }


def get_prediction_by_id(
    record_id: int, db_path: Path = DB_PATH
) -> Optional[Dict[str, Any]]:
    """Fetch a single prediction record by primary key."""
    with _connect(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM predictions WHERE id = ?", (record_id,)
        ).fetchone()
        return _row_to_dict(row) if row else None
