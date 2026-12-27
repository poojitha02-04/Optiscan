# OptiScan – Diabetic Retinopathy Screening System

OptiScan aims to support early screening of diabetic retinopathy through automated retinal image analysis. It processes retinal fundus images and predicts the severity level using a trained deep learning model.

**Live Application:** https://optiscan-ryde.vercel.app

## Features

- Retinal image upload and analysis
- CNN-based diabetic retinopathy classification
- Five-class severity prediction
- Prediction probabilities and result visualization
- Screening dashboard
- Prediction history and detailed result views
- REST API integration between frontend and backend

## System Architecture

<img width="3818" height="780" alt="System Architecture" src="https://github.com/user-attachments/assets/1067ecf7-59d7-4dd8-9887-e2c41d4d0c15" />

## Tech Stack

| Component | Technologies |
|---|---|
| **Frontend** | React.js, React Router, Vite, Tailwind CSS, Recharts, Lucide React |
| **Backend** | Python, FastAPI, Uvicorn, Pydantic |
| **Machine Learning** | PyTorch, Convolutional Neural Network (CNN) |
| **Image Processing** | Pillow, NumPy |
| **Database & Storage** | SQLite, Local File System |
| **Testing** | Pytest, HTTPX, FastAPI TestClient |

## Project Structure

```text
Optiscan/
├── backend/
│   ├── app/
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── main.py
│   │   ├── model.py
│   │   └── schemas.py
│   ├── models/
│   │   └── dr_cnn_model.pth
│   ├── tests/
│   │   ├── test_api.py
│   │   └── test_evaluation.py
│   ├── README.md
│   ├── evaluate.py
│   └── requirements.txt
│
├── frontend/
│   ├── src/
│   │   ├── api/
│   │   │   └── client.js
│   │   ├── components/
│   │   ├── constants/
│   │   │   └── drClasses.js
│   │   └── pages/
│   ├── .env.example
│   ├── index.html
│   ├── package.json
│   └── vite.config.js
│
├── .gitignore
└── README.md
```

## Dataset

The project uses the [Diabetic Retinopathy Dataset from Kaggle](https://www.kaggle.com/datasets/shajinrp/diabetic-retinopathy), containing **3,554 retinal images** across five classes.

| Class | Number of Images |
|---|---:|
| Mild | 527 |
| Moderate | 395 |
| No DR | 968 |
| Proliferative DR | 1,089 |
| Severe | 575 |
| **Total** | **3,554** |

The dataset is used to train the CNN model for five-class diabetic retinopathy classification.

## How to Run the Project

### Prerequisites

- Python 3.12
- Node.js and npm
- Git

### 1. Backend Setup (FastAPI + PyTorch, Python 3.12)

```powershell
cd backend
py -3.12 -m venv .venv
.venv\Scripts\activate
pip install --upgrade pip
pip install -r requirements.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

- **Backend URL:** http://127.0.0.1:8000
- **API Documentation:** http://127.0.0.1:8000/docs
- **Optional environment variables:**
  - `CORS_ORIGINS`: Comma-separated list of allowed browser origins
  - `OPTISCAN_DB_PATH`: Override SQLite database path (defaults to `backend/data/g_eye.db` to preserve existing records)
  - `OPTISCAN_MODEL_PATH`: Override model checkpoint path (defaults to `backend/models/dr_cnn_model.pth`)

### Running Backend Tests & Standalone Evaluation

```powershell
cd backend
.venv\Scripts\activate

# Check Python syntax
python -m compileall app tests evaluate.py

# Run backend tests
python -m pytest -v

# Evaluate on an independent labeled test dataset
python evaluate.py --data-dir path/to/test_dataset --output-json evaluation_report.json
```

### 2. Frontend Setup (React + Vite)

Open another terminal:

```powershell
cd frontend
npm install
npm run dev
```

Then open `http://localhost:5173` in your browser. For production deployments where the frontend and backend run on different origins, set `VITE_API_BASE_URL` (see `frontend/.env.example`) to your backend origin without a trailing slash (e.g. `https://your-backend.example.com`).

### Security Note

OptiScan is currently an educational single-workspace prototype without user authentication or per-user authorization on prediction history and stored images. Do not expose real patient data or operate it as a multi-user clinical system until authentication, ownership checks, HTTPS, and compliance controls are implemented. See `CODE_REVIEW_FIXES.md` for details.

## Deployment

- **Live Application:** https://optiscan-ryde.vercel.app