# OptiScan – Code Review & Audit Fixes (`C:\Users\poojitha\Optiscan`)

This document records every issue verified in `C:\Users\poojitha\Optiscan`, the exact fixes implemented, verification outputs, and remaining limitations.

---

## 1. Backend Fixes

### 1.1 Corrupted `backend/requirements.txt`
- **Problem:** Line 5 in commit `1ffce65` contained `torch==2.6.0+cpugit diff backend/requirements.txt`.
- **Fix:** Restored `torch==2.6.0+cpu` with `--extra-index-url https://download.pytorch.org/whl/cpu` in [requirements.txt](file:///C:/Users/poojitha/Optiscan/backend/requirements.txt). All unrelated packages left unchanged.
- **Note:** Python 3.12 is specified in `.python-version` and READMEs. This Windows host only has Python `3.13.14` installed (`py -0p`), so clean Python 3.12 venv installation should be executed on a host with Python 3.12 installed.

### 1.2 Secure Image Upload Validation (`backend/app/config.py`, `backend/app/main.py`)
- Added bounded 1 MB chunked streaming read (`_read_upload_bounded`) returning HTTP **413** when uploads exceed 15 MB.
- Configured `Image.MAX_IMAGE_PIXELS = 40_000_000`, `MAX_IMAGE_DIMENSION = 8192`, and `ALLOWED_IMAGE_FORMATS = {"PNG", "JPEG", "MPO", "BMP", "WEBP", "TIFF"}`.
- Validated image format and dimensions **before** calling `img.load()`.
- Escalated `Image.DecompressionBombWarning` to an exception via `warnings.catch_warnings()` and returned sanitized HTTP **400** messages without leaking internal parser exceptions.
- Preserved existing RGB conversion and `preprocess_fundus_image()` pipeline.

### 1.3 Strict PyTorch Model Loading (`backend/app/model.py`)
- Removed unsafe positional `zip` key matching inside `_align_state_dict()`.
- Removed unsafe `torch.load(..., weights_only=False)` pickle fallback; loads strictly with `weights_only=True`.
- Explicitly supports raw `state_dict`, `{"state_dict": ...}`, `{"model_state_dict": ...}`, and the standard `"module."` DataParallel/DDP prefix (with collision detection).
- Validates exact key set equality (reporting missing/unexpected keys), tensor types, exact shapes, floating-point dtypes, and finiteness (`torch.isfinite`), then calls `model.load_state_dict(..., strict=True)`.
- Verified `backend/models/dr_cnn_model.pth` is untouched (SHA-256 `606B0D0B7483A984DAE6442BBD322C44EC611A732729D538A959923D55D61C87`) and loads cleanly with `weights_only=True`.

### 1.4 SQLite Connection Management & Reliability (`backend/app/database.py`, `backend/app/main.py`)
- Added `@contextmanager def _connection(db_path)` that commits on success, rolls back on error, and **always closes** the connection in `finally` (fixing Python `sqlite3` context-manager connection leak).
- Configured `timeout=10.0`, `PRAGMA busy_timeout = 5000`, `PRAGMA foreign_keys = ON`, `PRAGMA journal_mode = WAL`, and `PRAGMA synchronous = NORMAL`.
- Added indexes `idx_predictions_created_at` and `idx_predictions_predicted_class`.
- Added `delete_prediction()` rollback if saving the preview JPEG fails after row insertion.
- Added safe `sqlite3.Error` handling in FastAPI endpoints and defensive `json.JSONDecodeError` handling in `_row_to_dict()`.
- Preserved default database filename (`backend/data/g_eye.db`) and legacy label normalization; overrideable via `OPTISCAN_DB_PATH`.
- Note: `C:\Users\poojitha\Optiscan\backend\data\` does not exist in this clean clone, so no records existed or were removed.

### 1.5 Security Hardening & Multi-User Authentication Status
- Hardened `/history/{record_id}/image` with resolved path containment (`image_path.is_relative_to(base_dir)`) and `X-Content-Type-Options: nosniff`.
- Tightened CORS methods (`["GET", "POST", "OPTIONS"]`) and headers (`["Content-Type", "Accept", "Authorization"]`), with configurable `CORS_ORIGINS`.
- Intentionally did **not** add fake/placeholder authentication. For multi-user deployment, implement a `users` table (Argon2/bcrypt), `user_id` FK on `predictions`, HttpOnly session cookies or short-lived JWTs, ownership checks on `/history`, `/history/{id}`, and `/history/{id}/image`, login/register UI, HTTPS, and rate limiting.

### 1.6 Naming Consistency
- Standardized product name to **OptiScan** across backend docstrings, `APP_NAME`, `DISCLAIMER_TEXT`, model README, tests, `frontend/package.json`, `frontend/index.html`, `Navbar`, `Footer`, `DisclaimerBox`, `ModelStatusBanner`, and `LandingPage`.

---

## 2. Frontend Fixes

### 2.1 Dependency Security (React Router v7, Vite 6, esbuild)
- Upgraded `react-router-dom` from `6.30.6` to **`7.18.8`** (fixing ReDoS `GHSA-x8j4-g9rr-8j87`, open redirect, and SSR hydration advisories).
- Upgraded `vite` from `5.4.21` to **`6.4.6`** and `@vitejs/plugin-react` to **`4.7.0`** (which pulls `esbuild@^0.25.0`), fixing all Vite (`<=6.4.5`, including critical `GHSA-p4f5-76q4-ffq7`) and `esbuild` (`<=0.24.2`, `GHSA-67mh-4wv8-2f99`) vulnerabilities.
- Performed targeted upgrades **without** `npm audit fix --force`.
- Post-upgrade `npm audit`: **`found 0 vulnerabilities`**.

### 2.2 Code Splitting & Bundle Optimization
- Converted all 5 route pages to `React.lazy()` + `<Suspense>` in [App.jsx](file:///C:/Users/poojitha/Optiscan/frontend/src/App.jsx).
- Lazy-loaded `ProbabilityChart` in [PredictionDetailCard.jsx](file:///C:/Users/poojitha/Optiscan/frontend/src/components/PredictionDetailCard.jsx).
- Configured `build.rollupOptions.output.manualChunks` in [vite.config.js](file:///C:/Users/poojitha/Optiscan/frontend/vite.config.js) (`react-vendor`, `icons`, `charts`).
- Verified build: **0 warnings**, entry chunk `index-*.js` is **9.20 kB** (`3.56 kB` gzip).

### 2.3 Centralized `VITE_API_BASE_URL` & Historical Image URLs
- Exported `API_BASE` and added `resolveApiUrl(path)` in [client.js](file:///C:/Users/poojitha/Optiscan/frontend/src/api/client.js).
- Updated [PredictionDetailCard.jsx](file:///C:/Users/poojitha/Optiscan/frontend/src/components/PredictionDetailCard.jsx) to use `resolveApiUrl(record.image_url)` so `/api/history/{id}/image` works against any `VITE_API_BASE_URL` format.
- Added [frontend/.env.example](file:///C:/Users/poojitha/Optiscan/frontend/.env.example).

### 2.4 Object URL Cleanup & Stale Request Prevention (`AnalyzePage.jsx`)
- Made `useEffect([previewUrl])` the single owner of `URL.revokeObjectURL()`.
- Reset `inputRef.current.value = ""` on validation error and clear.
- Added `requestIdRef` and `isMountedRef` guards so late API responses/errors after rapid file replacement, clearing, or unmount are ignored.

---

## 3. Standalone Model Evaluation (`backend/evaluate.py`, `backend/tests/test_evaluation.py`)

- Added standalone pure-NumPy CLI evaluation script separate from FastAPI inference computing:
  - Accuracy, per-class & macro Precision, Recall (Sensitivity), Specificity, F1-score, and 5×5 Confusion Matrix.
- Added 3 unit tests for metric calculations (all passed).
- **No model evaluation metrics are reported or fabricated** because no independent labeled test dataset is included in this repository.

---

## 4. Verification Summary

- `python -m compileall app tests evaluate.py`: passed cleanly.
- `python -m pytest -v`: **12 passed, 0 failed** (1 Starlette `httpx`/`httpx2` deprecation warning).
- `npm run build` (`vite v6.4.6`): passed in **5.17s** with **0 warnings**.
- `npm audit`: **0 vulnerabilities**.
- End-to-end API smoke test (`TestClient` with real `dr_cnn_model.pth` and temp SQLite DB): verified `/health`, `/predict`, `/history`, `/history/{id}`, `/history/{id}/image` (`nosniff`), and corrupt upload rejection.

---

## 5. Remaining Limitations

- Python 3.12 is not installed on this Windows host; tests ran using Python `3.13.14` (`torch 2.15.0`). Create a Python 3.12 venv on deployment/dev hosts with Python 3.12 installed.
- No labeled independent test dataset is stored locally; run `backend/evaluate.py --data-dir <path>` after downloading/splitting the Kaggle dataset.
- Multi-user authentication & authorization remain unimplemented by design until a real user/account layer is added.
