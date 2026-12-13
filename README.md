# OptiScan – Diabetic Retinopathy Screening System

OptiScan aims to support early screening of diabetic retinopathy through automated retinal image analysis. It processes retinal fundus images and predicts the severity level using a trained deep learning model.

> **Disclaimer:** OptiScan is an educational screening prototype and is **not** a clinical diagnostic system. Always consult a qualified ophthalmologist or healthcare professional for medical diagnosis.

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
│   │   └── test_api.py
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

### 1. Backend Setup (FastAPI + PyTorch)

```powershell
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

- **Backend URL:** http://127.0.0.1:8000
- **API Documentation:** http://127.0.0.1:8000/docs

### 2. Frontend Setup (React + Vite)

Open another terminal:

```powershell
cd frontend
npm install
npm run dev
```

Then open `http://localhost:5173` in your browser.

## Deployment

- **Live Application:** https://optiscan-ryde.vercel.app
- **Repository:** https://github.com/poojitha02-04/Optiscan