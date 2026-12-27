# OptiScan Backend (FastAPI + PyTorch)

This directory contains the FastAPI inference API, strict PyTorch CNN loader, SQLite persistence layer, automated tests, and standalone model evaluation CLI for **OptiScan – Diabetic Retinopathy Screening System**.

## Requirements

- **Python 3.12** (specified in `.python-version`; compatible CPU-only PyTorch wheel: `torch==2.6.0+cpu`)
- Trained checkpoint at `backend/models/dr_cnn_model.pth`

## Setup

```powershell
cd backend
py -3.12 -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

> If Python 3.12 is installed under a different command, replace `py -3.12` with your Python 3.12 executable path.

## Environment Variables (Optional)

| Variable | Default | Purpose |
|---|---|---|
| `OPTISCAN_MODEL_PATH` | `backend/models/dr_cnn_model.pth` | Override model checkpoint path |
| `OPTISCAN_DB_PATH` | `backend/data/g_eye.db` | Override SQLite DB path (defaults to legacy filename to preserve existing records) |
| `CORS_ORIGINS` | Localhost + Vercel URLs | Comma-separated allowed browser origins |

## Running the API Server

```powershell
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Interactive OpenAPI docs: `http://127.0.0.1:8000/docs`

## Testing & Compilation Checks

```powershell
python -m compileall app tests evaluate.py
python -m pytest -v
```

## Standalone Model Evaluation

Evaluate the trained checkpoint on an **independent labeled test set** organized into class subfolders (`Mild`, `Moderate`, `No_DR`, `Proliferate_DR`, `Severe`):

```powershell
python evaluate.py --data-dir path/to/test_dataset --output-json evaluation_report.json
```

This script is intentionally separate from normal API inference and reports accuracy, precision, recall (sensitivity), specificity, macro F1-score, and the confusion matrix without fabricating metrics.
