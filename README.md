# G-Eye – Diabetic Retinopathy Screening System

An educational Diabetic Retinopathy screening prototype built with **React + Vite + Tailwind CSS + Recharts** on the frontend and **FastAPI + PyTorch + Pillow + NumPy + SQLite** on the backend.

> **Disclaimer:** G-Eye is an educational screening research prototype and is **not** a clinical diagnostic system. Displayed softmax outputs are uncalibrated model scores. Always consult a qualified ophthalmologist or healthcare professional for medical diagnosis.

## Project Structure

```text
Optiscan/
├── backend/
│   ├── app/
│   │   ├── config.py        # Class labels, paths, preprocessing constants
│   │   ├── database.py      # SQLite persistence for prediction history
│   │   ├── main.py          # FastAPI routes (/health, /predict, /history, /history/{id})
│   │   ├── model.py         # Exact RetinalDRCNN architecture & preprocessing
│   │   └── schemas.py       # Pydantic API schemas
│   ├── models/
│   │   └── dr_cnn_model.pth # Kaggle-trained PyTorch CNN weights
│   ├── tests/
│   │   └── test_api.py      # Pytest test suite
│   └── requirements.txt
└── frontend/
    ├── src/
    │   ├── api/client.js
    │   ├── components/
    │   ├── constants/drClasses.js
    │   └── pages/
    ├── index.html
    ├── package.json
    └── vite.config.js
```

## Model Details

- **Checkpoint**: `backend/models/dr_cnn_model.pth`
- **Preprocessing**: RGB conversion → Resize `224 × 224` → Tensor `[0.0, 1.0]` (no additional normalization)
- **Output Classes (`0` – `4`)**:
  - `0`: `Mild`
  - `1`: `Moderate`
  - `2`: `No_DR`
  - `3`: `Proliferate_DR`
  - `4`: `Severe`

## Running Locally

### 1. Backend (FastAPI + PyTorch)

```powershell
cd backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

### 2. Frontend (React + Vite)

```powershell
cd frontend
npm run dev
```

Then open `http://localhost:5173`.
