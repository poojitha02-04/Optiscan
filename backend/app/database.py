"""SQLite persistence layer for OptiScan Diabetic Retinopathy screening history."""

from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
from typing import Any, Dict, Iterator, List, Optional

from app.config import CLASS_NAMES, DB_PATH

SQLITE_CONNECT_TIMEOUT_SECONDS = 10.0
SQLITE_BUSY_TIMEOUT_MS = 5000


@contextmanager
def _connection(db_path: Path) -> Iterator[sqlite3.Connection]:
    """Open a managed SQLite connection with WAL mode, transaction handling, and cleanup."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), timeout=SQLITE_CONNECT_TIMEOUT_SECONDS)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute(f"PRAGMA busy_timeout = {SQLITE_BUSY_TIMEOUT_MS}")
        conn.execute("PRAGMA foreign_keys = ON")
        # WAL improves concurrent read/write behavior without affecting existing data.
        conn.execute("PRAGMA journal_mode = WAL")
        conn.execute("PRAGMA synchronous = NORMAL")
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: Path = DB_PATH) -> None:
    """Create or migrate the predictions table and indexes without deleting existing data."""
    with _connection(db_path) as conn:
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

        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_predictions_created_at
            ON predictions (created_at DESC)
            """
        )
        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_predictions_predicted_class
            ON predictions (predicted_class)
            """
        )


def _row_to_dict(row: sqlite3.Row) -> Dict[str, Any]:
    raw_probs: Dict[str, Any] = {}
    if row["probabilities_json"]:
        try:
            decoded = json.loads(row["probabilities_json"])
            if isinstance(decoded, dict):
                raw_probs = decoded
        except (json.JSONDecodeError, TypeError):
            raw_probs = {}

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

    stored_image_name = (
        row["stored_image_name"] if "stored_image_name" in row.keys() else None
    )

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

    with _connection(db_path) as conn:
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
        record_id = cursor.lastrowid
        row = conn.execute(
            "SELECT * FROM predictions WHERE id = ?", (record_id,)
        ).fetchone()
        if row is None:
            raise sqlite3.DatabaseError("Failed to read back inserted prediction record.")
        return _row_to_dict(row)


def update_stored_image_name(
    record_id: int, stored_image_name: str, db_path: Path = DB_PATH
) -> Optional[Dict[str, Any]]:
    """Attach the saved preview filename to a newly inserted record."""
    with _connection(db_path) as conn:
        conn.execute(
            "UPDATE predictions SET stored_image_name = ? WHERE id = ?",
            (stored_image_name, record_id),
        )
        row = conn.execute(
            "SELECT * FROM predictions WHERE id = ?", (record_id,)
        ).fetchone()
        return _row_to_dict(row) if row else None


def delete_prediction(record_id: int, db_path: Path = DB_PATH) -> bool:
    """Delete a prediction record by primary key (used for rollback on save error)."""
    with _connection(db_path) as conn:
        cursor = conn.execute("DELETE FROM predictions WHERE id = ?", (record_id,))
        return cursor.rowcount > 0


def list_predictions(
    limit: int = 100, offset: int = 0, db_path: Path = DB_PATH
) -> Dict[str, Any]:
    """Return DR summary metrics and paginated prediction history ordered newest first."""
    with _connection(db_path) as conn:
        all_rows = conn.execute("SELECT * FROM predictions ORDER BY id DESC").fetchall()

    distribution: Dict[str, int] = {name: 0 for name in CLASS_NAMES}
    confidences: List[float] = []
    parsed_rows: List[Dict[str, Any]] = []

    for row in all_rows:
        item = _row_to_dict(row)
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
    with _connection(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM predictions WHERE id = ?", (record_id,)
        ).fetchone()
    return _row_to_dict(row) if row else None
