# OptiScan – Code Review Fixes

This document records every senior developer review finding verified against the repository, the exact changes made, verification results, and remaining limitations.

---

## Phase 1 – Backend Dependencies (`backend/requirements.txt`)

- **Original problem:** Commit `1ffce65` corrupted the PyTorch dependency line to `torch==2.6.0+cpugit diff backend/requirements.txt`. At inspection time, the working tree had an uncommitted edit changing it to `torch==2.6.0` while retaining `--extra-index-url https://download.pytorch.org/whl/cpu`.
- **Root cause:** Accidental terminal command paste inside `backend/requirements.txt`. In addition, specifying `torch==2.6.0` without `+cpu` while using `--extra-index-url` can cause `pip` to pull the larger CUDA wheel from PyPI instead of the CPU wheel.
- **Files modified:** [requirements.txt](file:///c:/Users/poojitha/OneDrive/Desktop/Optiscan/backend/requirements.txt)
- **Changes implemented:** Restored `torch==2.6.0+cpu` with `--extra-index-url https://download.pytorch.org/whl/cpu`. Left all unrelated dependencies untouched.
- **Why the solution works:** `torch==2.6.0+cpu` is published on PyTorch's CPU wheel index with Python 3.12 compatibility (and matches commit `76df9c3`).
- **Tests performed:** Verified file contents and git history (`git show 1ffce65`). Full clean reinstall inside a Python 3.12 venv could not be executed locally because Python 3.12 is not installed on this machine (see Phase 2).
- **Remaining limitations:** Local environment has Python 3.13.14 only; clean Python 3.12 install should be verified on a host with Python 3.12 installed.

---

## Phase 2 – Python Environment and Testing

- **Original problem:** `README.md` and `backend/.python-version` specify Python **3.12**, while the existing local `backend/.venv` uses **Python 3.13.14**.
- **Root cause:** Only Python 3.13 (`3.13.14`) is installed on this Windows host (`py -0p` lists only `-V:3.13`).
- **Files modified:** [README.md](file:///c:/Users/poojitha/OneDrive/Desktop/Optiscan/README.md) (documented `py -3.12 -m venv .venv`, pytest, and env vars).
- **Installed versions in local `backend/.venv` (Python 3.13.14):**
  - `fastapi==0.168.0`, `uvicorn==0.56.0`, `python-multipart==0.0.34`
  - `torch==2.15.0`, `pillow==13.0.0`, `numpy==2.5.5`, `pydantic==2.14.4`
  - `pytest==9.2.0`, `httpx==0.29.0`
- **Tests performed:** Ran `python -m pytest -v` inside `backend/`:
  - Baseline: **6 passed, 0 failed** (1 Starlette deprecation warning about `httpx`/`httpx2`).
  - Post-fix: **12 passed, 0 failed** (1 Starlette deprecation warning).
- **Remaining limitations:**
  - Python 3.12 is not installed on this machine, so the existing working Python 3.13.14 `.venv` was preserved instead of deleted.
  - One upstream warning: `StarletteDeprecationWarning: Using httpx with starlette.testclient is deprecated; install httpx2 instead.` (not modified to avoid arbitrary dependency changes).

---

## Phase 3 – React Router Security

- **Original problem:** `frontend/package.json` specified `"react-router-dom": "^6.28.0"` (locked to `6.30.6`). `npm audit` reported **4 vulnerabilities** affecting `react-router` / `react-router-dom`:
  - **High:** `GHSA-x8j4-g9rr-8j87` — Polynomial-time ReDoS in `matchPath` and `matchRoutes` trailing-slash handling (`>=6.0.0 <7.18.3`).
  - **Moderate:** `GHSA-wrjc-x8rr-h8h6` — Open redirect via backslash in `<Link>` and `useNavigate` (`>=6.0.0 <7.18.0`).
  - **Moderate:** `GHSA-337j-9hxr-rhxg` — Arbitrary constructor injection via `deserializeErrors()` in SSR hydration (`>=6.4.0 <7.18.0`).
  - **Moderate:** `GHSA-7m2v-44vx-v55w` — Open redirect via tab character in `redirect()` paths (`>=6.4.0 <7.18.3`).
- **Root cause:** No patched 6.x release addresses all four advisories; all require `react-router` `>=7.18.3`.
- **Files modified:** [package.json](file:///c:/Users/poojitha/OneDrive/Desktop/Optiscan/frontend/package.json), [package-lock.json](file:///c:/Users/poojitha/OneDrive/Desktop/Optiscan/frontend/package-lock.json)
- **Changes implemented:** Installed `react-router-dom@7.18.8` directly (without `npm audit fix --force`). Verified peer dependencies (`react >=18`, `react-dom >=18`, `node >=20.0.0`) match this project (`react@18.3.1`, Node `v22.14.0`). Existing `BrowserRouter`, `Routes`, `Route`, `Navigate`, `Link`, `NavLink`, and `useParams` usage is fully compatible with React Router 7.
- **Why the solution works:** Upgrading to `7.18.8` pulls patched `react-router` code resolving all 4 advisories while preserving all routes and navigation behavior.
- **Tests performed:** `npm run build` succeeded with 0 errors; `npm audit` confirmed **0 React Router vulnerabilities** remain (total vulnerabilities dropped from 4 to 2; high dropped from 1 to 0).
- **Remaining limitations:** `npm audit` still reports **2 dev-dependency vulnerabilities** (`esbuild <=0.24.2` moderate and `vite <=6.4.5` critical dev-server RCE `GHSA-p4f5-76q4-ffq7`). Both affect the Vite dev server and require a major Vite upgrade (`5.x` -> `8.x`). They were intentionally NOT force-upgraded per review rules and do not get bundled into static production assets; do not expose `vite dev` to untrusted networks.

---

## Phase 4 – API URL Configuration

- **Original problem:** While `fetchHealth`, `predictImage`, `fetchHistory`, and `fetchHistoryRecord` used `VITE_API_BASE_URL`, `PredictionDetailCard.jsx` rendered historical preview images directly using `record.image_url`, which the backend returns as `"/api/history/{id}/image"`. In split deployments (e.g., Vercel frontend + separate FastAPI origin), that path points to the **frontend** host instead of `VITE_API_BASE_URL`, breaking historical image previews.
- **Root cause:** Relative `/api/...` path returned by the backend assumed the Vite dev-server proxy.
- **Files modified:** [client.js](file:///c:/Users/poojitha/OneDrive/Desktop/Optiscan/frontend/src/api/client.js), [PredictionDetailCard.jsx](file:///c:/Users/poojitha/OneDrive/Desktop/Optiscan/frontend/src/components/PredictionDetailCard.jsx)
- **Files created:** [.env.example](file:///c:/Users/poojitha/OneDrive/Desktop/Optiscan/frontend/.env.example)
- **Changes implemented:**
  - Exported `API_BASE` and added `resolveApiUrl(path)` in `client.js`, which strips a leading `/api` prefix when joining with `API_BASE` (while leaving absolute `http(s)://`, `blob:`, and `data:` URLs untouched).
  - Updated `PredictionDetailCard.jsx` to pass `record.image_url` through `resolveApiUrl()`.
  - Preserved the backend API response contract (`image_url: "/api/history/{id}/image"`).
- **Why the solution works:** Works identically for local Vite proxy (`/api`), deployed backend origin (`https://api.example.com`), and deployed backend with prefix (`https://api.example.com/api`).
- **Tests performed:** Verified all four URL-resolution cases with Node.js and verified production build.
- **Remaining limitations:** Ensure `VITE_API_BASE_URL` is configured in Vercel/hosting environment variables when deploying.

---

## Phase 5 – Image Security

- **Original problem:** `predict_retinal_image` read the entire upload into memory (`await file.read()`) before checking size, did not enforce `Image.MAX_IMAGE_PIXELS`, did not cap image width/height or total decoded pixels, did not validate `img.format`, did not treat `DecompressionBombWarning` as an error, and echoed raw parser exception messages to clients.
- **Root cause:** Insufficient defensive checks around untrusted image uploads and Pillow decoding.
- **Files modified:** [config.py](file:///c:/Users/poojitha/OneDrive/Desktop/Optiscan/backend/app/config.py), [main.py](file:///c:/Users/poojitha/OneDrive/Desktop/Optiscan/backend/app/main.py)
- **Changes implemented:**
  - Configured `MAX_IMAGE_DIMENSION = 8192`, `MAX_IMAGE_PIXELS = 40_000_000`, `ALLOWED_IMAGE_FORMATS = {"PNG", "JPEG", "MPO", "BMP", "WEBP", "TIFF"}`, and `UPLOAD_READ_CHUNK_BYTES = 1 MB`.
  - Set `Image.MAX_IMAGE_PIXELS = MAX_IMAGE_PIXELS`.
  - Added `_read_upload_bounded()` to stream uploads in 1 MB chunks and abort with HTTP **413** when exceeding 15 MB.
  - Added `_decode_and_validate_image()` to validate actual image format (`img.format`), positive dimensions, max width/height, and max pixel count **before** calling `img.load()`, while catching `DecompressionBombError`, `DecompressionBombWarning` (escalated via `warnings.simplefilter("error", ...)`), `UnidentifiedImageError`, `OSError`, and `ValueError` with safe error messages.
  - Preserved the exact RGB conversion and `preprocess_fundus_image()` pipeline.
- **Tests performed:** Automated tests verified rejection of invalid extensions (400), empty files (400), disguised GIF files (400), corrupted PNGs with sanitized error messages (400), oversized uploads (413), and oversized dimensions (400), plus successful inference on valid PNGs.
- **Remaining limitations:** For internet-facing production deployments, consider adding server-level request body limits (reverse proxy/Nginx/platform limit) and upload rate limiting.

---

## Phase 6 – Database Security (Authentication & Authorization)

- **Original problem:** `/predict`, `/history`, `/history/{id}`, and `/history/{id}/image` have no authentication or per-user ownership checks, meaning any caller with network access can view all stored screening records and retinal preview images.
- **Root cause:** OptiScan was built as a single-workspace educational prototype with no user accounts, login UI, password hashing, or `user_id` column in SQLite.
- **Files modified:** [main.py](file:///c:/Users/poojitha/OneDrive/Desktop/Optiscan/backend/app/main.py), [config.py](file:///c:/Users/poojitha/OneDrive/Desktop/Optiscan/backend/app/config.py)
- **Changes implemented (without placeholder auth):**
  - Hardened `/history/{record_id}/image` with resolved path containment (`image_path.is_relative_to(base_dir)`) and `X-Content-Type-Options: nosniff` header.
  - Tightened CORS methods (`["GET", "POST", "OPTIONS"]`) and headers (`["Content-Type", "Accept", "Authorization"]`) and made allowed origins configurable via `CORS_ORIGINS`.
  - Intentionally did **not** add fake/placeholder authentication.
- **Tests performed:** Verified `nosniff` header and valid serving on `/history/{id}/image` via TestClient against a temp copy of the existing database.
- **Remaining limitations (Required Architecture for Multi-User Deployment):**
  1. Add a `users` table (`id`, `email` unique, `password_hash` via Argon2/bcrypt, `role`, `created_at`).
  2. Add a `user_id` foreign key column to `predictions` (with migration plan for the 32 existing unowned records—e.g., assign to an admin/legacy workspace).
  3. Implement `/auth/register`, `/auth/login`, `/auth/logout`, `/auth/me` using signed HttpOnly `Secure` `SameSite=Lax` session cookies or short-lived JWTs.
  4. Scope `POST /predict` to the authenticated user, filter `GET /history` by `WHERE user_id = ?`, and enforce ownership on `GET /history/{id}` and `GET /history/{id}/image` (returning `404` or `403` for other users' records).
  5. Add login/register views and authenticated requests in the React frontend.
  6. Add rate limiting, HTTPS enforcement, and audit logging.

---

## Phase 7 – Machine Learning Model Loading (`backend/app/model.py`)

- **Original problem:**
  1. `_align_state_dict()` fell back to **unsafe positional matching** (`zip(expected_keys, raw_items)`) when checkpoint keys did not match `RetinalDRCNN`, allowing swapped or mismatched weights to load silently if tensor shapes matched.
  2. `load()` fell back to `torch.load(..., weights_only=False)`, which executes arbitrary Python pickle code if a checkpoint file is untrusted.
  3. Non-tensor dictionary entries were silently filtered out rather than rejected.
- **Root cause:** Overly permissive compatibility fallbacks.
- **Files modified:** [model.py](file:///c:/Users/poojitha/OneDrive/Desktop/Optiscan/backend/app/model.py), [test_api.py](file:///c:/Users/poojitha/OneDrive/Desktop/Optiscan/backend/tests/test_api.py)
- **Changes implemented:**
  - Removed unsafe positional matching completely.
  - Removed `weights_only=False` fallback; loads strictly with `torch.load(..., weights_only=True)`.
  - Explicitly supports raw `state_dict` mappings, `{"state_dict": ...}`, `{"model_state_dict": ...}`, and the standard `"module."` DataParallel/DDP prefix (with duplicate-key collision check).
  - Strictly validates exact key set equality (reporting missing/unexpected keys), tensor types, exact shapes, floating-point dtypes, and finiteness (`torch.isfinite`), then calls `model.load_state_dict(..., strict=True)`.
  - Kept `RetinalDRCNN` architecture and `preprocess_fundus_image()` unchanged.
  - Updated `test_api.py`: replaced the old unsafe `strip_prefix` (`features.` -> `f_`) success case with explicit `module_prefix` success testing and added `test_invalid_checkpoints_are_rejected` verifying renamed keys, missing keys, shape mismatches, NaN weights, and non-dict payloads are all rejected.
- **Why the solution works:** Inspection confirmed the real `backend/models/dr_cnn_model.pth` is an `OrderedDict` that loads cleanly with `weights_only=True` and matches all 10 `RetinalDRCNN` parameter keys and shapes identically.
- **Tests performed:** `test_real_dr_checkpoint_loads_strictly` and `test_invalid_checkpoints_are_rejected` both passed.
- **Remaining limitations:** None for `dr_cnn_model.pth`.

---

## Phase 8 – Model Evaluation (`backend/evaluate.py`)

- **Original problem:** The repository had no standalone evaluation pipeline for computing clinical/ML metrics on an independent held-out test dataset.
- **Root cause:** Training was performed externally on Kaggle and only the exported `.pth` weights were included.
- **Files created:** [evaluate.py](file:///c:/Users/poojitha/OneDrive/Desktop/Optiscan/backend/evaluate.py), [test_evaluation.py](file:///c:/Users/poojitha/OneDrive/Desktop/Optiscan/backend/tests/test_evaluation.py)
- **Changes implemented:** Implemented a standalone CLI evaluation script (separate from FastAPI inference) reusing `DRModelService` and `CLASS_NAMES`, using pure NumPy to compute:
  - Accuracy
  - Per-class & Macro Precision
  - Per-class & Macro Recall (Sensitivity)
  - Per-class & Macro Specificity
  - Per-class & Macro F1-score
  - 5×5 Confusion Matrix
  - Optional JSON report export (`--output-json`)
- **Tests performed:** Unit tests in `test_evaluation.py` passed (3/3) for perfect predictions, mixed predictions with zero-support classes, and invalid inputs. CLI `--help` verified.
- **Remaining limitations:** No labeled independent test dataset is stored inside the repository, so **no actual model evaluation metrics are reported or fabricated**. Run `python evaluate.py --data-dir <path_to_test_set>` once you download/split the dataset.

---

## Phase 9 – SQLite Improvements (`backend/app/database.py`)

- **Original problem:**
  - `with sqlite3.connect(...) as conn:` only commits/rolls back transactions—it does **not** close connections in Python's `sqlite3`, risking leaked file descriptors.
  - No `timeout`, `busy_timeout`, or `WAL` journal mode configured for concurrent access.
  - No indexes on `created_at` or `predicted_class`.
  - Database errors were not cleanly caught at the API layer.
- **Root cause:** Minimal initial persistence helper.
- **Files modified:** [database.py](file:///c:/Users/poojitha/OneDrive/Desktop/Optiscan/backend/app/database.py), [main.py](file:///c:/Users/poojitha/OneDrive/Desktop/Optiscan/backend/app/main.py)
- **Changes implemented:**
  - Added `@contextmanager def _connection(db_path)` with `timeout=10.0`, `PRAGMA busy_timeout = 5000`, `PRAGMA foreign_keys = ON`, `PRAGMA journal_mode = WAL`, `PRAGMA synchronous = NORMAL`, explicit rollback on error, and guaranteed `conn.close()` in `finally`.
  - Added indexes `idx_predictions_created_at` and `idx_predictions_predicted_class`.
  - Added `delete_prediction()` cleanup if preview image writing fails after inserting the DB row.
  - Added `sqlite3.Error` handling returning safe HTTP 500 messages in `main.py`.
  - Added defensive `json.JSONDecodeError` handling in `_row_to_dict()`.
  - Preserved all 32 existing records in `backend/data/g_eye.db` and legacy label normalization.
- **Tests performed:** Verified WAL mode, both indexes, legacy label normalization, and end-to-end reads on a temporary copy of `g_eye.db` (all 32 rows intact).
- **Remaining limitations:** `list_predictions()` still loads rows in Python to handle legacy non-DR row normalization accurately. For large production volumes (>10k+ records) or multi-instance deployments, migrate to PostgreSQL and aggregate in SQL.

---

## Phase 10 – Frontend Performance

- **Original problem:** Initial production build produced a single **636.50 kB** JS bundle (`179.27 kB` gzip) triggering Vite's >500 kB chunk warning.
- **Root cause:** All 5 pages and the Recharts charting library were eagerly imported into the entry chunk.
- **Files modified:** [App.jsx](file:///c:/Users/poojitha/OneDrive/Desktop/Optiscan/frontend/src/App.jsx), [PredictionDetailCard.jsx](file:///c:/Users/poojitha/OneDrive/Desktop/Optiscan/frontend/src/components/PredictionDetailCard.jsx), [vite.config.js](file:///c:/Users/poojitha/OneDrive/Desktop/Optiscan/frontend/vite.config.js)
- **Changes implemented:**
  - Converted all 5 route pages to `React.lazy()` wrapped in `<Suspense>`.
  - Lazy-loaded `ProbabilityChart` inside `PredictionDetailCard.jsx`.
  - Added `build.rollupOptions.output.manualChunks` separating `react-vendor`, `charts` (`recharts`/`d3-*`), and `icons` (`lucide-react`).
  - Confirmed all 5 runtime dependencies are actively used (none removed).
- **Tests performed:** `npm run build` completed cleanly with **zero chunk-size warnings**:
  - Entry chunk `index-*.js`: **9.06 kB** (gzip **3.51 kB**) — down from **636.50 kB** (**98.6% reduction** in initial app entry).
  - Route chunks: **1.32–8.63 kB** each.
  - `icons`: **12.19 kB** (gzip **2.84 kB**).
  - `react-vendor`: **181.44 kB** (gzip **59.44 kB**).
  - `charts` (lazy-loaded on chart views only): **413.58 kB** (gzip **111.67 kB**).
- **Remaining limitations:** None.

---

## Phase 11 – Naming Consistency

- **Original problem:** Product name appeared as `G-Eye` in backend metadata, disclaimers, docstrings, `package.json`, HTML title, Navbar, Footer, banners, and LandingPage, while the project is named `OptiScan`.
- **Files modified:** [__init__.py](file:///c:/Users/poojitha/OneDrive/Desktop/Optiscan/backend/app/__init__.py), [config.py](file:///c:/Users/poojitha/OneDrive/Desktop/Optiscan/backend/app/config.py), [database.py](file:///c:/Users/poojitha/OneDrive/Desktop/Optiscan/backend/app/database.py), [main.py](file:///c:/Users/poojitha/OneDrive/Desktop/Optiscan/backend/app/main.py), [schemas.py](file:///c:/Users/poojitha/OneDrive/Desktop/Optiscan/backend/app/schemas.py), [README.md](file:///c:/Users/poojitha/OneDrive/Desktop/Optiscan/backend/models/README.md), [test_api.py](file:///c:/Users/poojitha/OneDrive/Desktop/Optiscan/backend/tests/test_api.py), [package.json](file:///c:/Users/poojitha/OneDrive/Desktop/Optiscan/frontend/package.json), [index.html](file:///c:/Users/poojitha/OneDrive/Desktop/Optiscan/frontend/index.html), [DisclaimerBox.jsx](file:///c:/Users/poojitha/OneDrive/Desktop/Optiscan/frontend/src/components/DisclaimerBox.jsx), [Footer.jsx](file:///c:/Users/poojitha/OneDrive/Desktop/Optiscan/frontend/src/components/Footer.jsx), [ModelStatusBanner.jsx](file:///c:/Users/poojitha/OneDrive/Desktop/Optiscan/frontend/src/components/ModelStatusBanner.jsx), [Navbar.jsx](file:///c:/Users/poojitha/OneDrive/Desktop/Optiscan/frontend/src/components/Navbar.jsx), [LandingPage.jsx](file:///c:/Users/poojitha/OneDrive/Desktop/Optiscan/frontend/src/pages/LandingPage.jsx).
- **Important note on database filename:** `backend/data/g_eye.db` was intentionally **kept** as the default filename so the 32 existing records remain immediately accessible without destructive renaming. Use `OPTISCAN_DB_PATH` to point new deployments to a custom filename such as `optiscan.db`.
- **Tests performed:** Verified `/health` returns `"OptiScan – Diabetic Retinopathy Screening System"` and `/predict` disclaimer mentions `OptiScan`.

---

## Phase 12 – React State Cleanup (`AnalyzePage.jsx`)

- **Original problem:** `AnalyzePage.jsx` revoked object URLs inside both event handlers and `useEffect` (double revocation / stale closure risk), did not clear the file input value on validation errors, and did not guard against stale in-flight `predictImage()` responses overwriting state after rapid file replacement, clearing, or unmount.
- **Files modified:** [AnalyzePage.jsx](file:///c:/Users/poojitha/OneDrive/Desktop/Optiscan/frontend/src/pages/AnalyzePage.jsx)
- **Changes implemented:**
  - Made `useEffect([previewUrl])` the **single source of truth** for `URL.revokeObjectURL()` cleanup.
  - Added `requestIdRef` and `isMountedRef` so any in-flight prediction response or error is discarded if the user selects another image, clears, or leaves the page.
  - Reset `inputRef.current.value = ""` on validation error so re-selecting files always triggers `onChange`.
- **Tests performed:** Verified production build succeeded cleanly with zero errors.
- **Remaining limitations:** Manual browser testing of rapid drag/drop replacement is recommended.
