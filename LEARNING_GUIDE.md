# OptiScan – Beginner-Friendly Learning Guide

This guide explains the fixes applied to `C:\Users\poojitha\Optiscan` in plain language so you can understand and present every improvement confidently.

---

## 1. Why `torch==2.6.0+cpu` Is Used
Cloud servers without NVIDIA GPUs don't need huge CUDA libraries. Pinning `torch==2.6.0+cpu` with `--extra-index-url https://download.pytorch.org/whl/cpu` keeps backend installs small, fast, and compatible with Python 3.12.

## 2. Strict Model Loading (`backend/app/model.py`)
- `weights_only=True` prevents arbitrary Python code execution from untrusted `.pth` files.
- Removing positional `zip()` matching prevents silently loading swapped layer weights.
- Only exact parameter keys (plus PyTorch's standard `"module."` multi-GPU prefix) are accepted, and shapes, dtypes, and `NaN`/`Inf` values are checked before calling `load_state_dict(..., strict=True)`.

## 3. Image Upload Defenses (`backend/app/main.py`)
Checking `.png` or `.jpg` isn't enough because files can be renamed. We now:
1. Read uploads in 1 MB chunks and stop immediately above 15 MB (HTTP `413`).
2. Inspect `img.format` and `(width, height)` before decoding pixel data (max 8192 px/side, max 40M pixels).
3. Set `Image.MAX_IMAGE_PIXELS` and treat `DecompressionBombWarning` as an error to stop decompression bombs.
4. Return safe error messages that don't leak internal parser exceptions.

## 4. SQLite WAL Mode, Busy Timeout & Closing (`backend/app/database.py`)
In Python, `with sqlite3.connect(...) as conn:` commits/rolls back transactions **without closing the connection**. Our `_connection()` context manager always calls `conn.close()` in `finally`, enables `WAL` mode for smoother concurrent reads/writes, sets `busy_timeout = 5000`, and adds indexes on `created_at` and `predicted_class`.

## 5. Dependency Security Upgrades (`frontend/package.json`)
- **`react-router-dom@7.18.8`** fixes the high ReDoS and open-redirect advisories in v6. Existing `BrowserRouter`, `Routes`, `Route`, `Link`, `NavLink`, `Navigate`, and `useParams` usage works cleanly in v7.
- **`vite@6.4.6` + `@vitejs/plugin-react@4.7.0`** pulls `esbuild@^0.25.0`, fixing all Vite and esbuild advisories without breaking the project or using `npm audit fix --force`. Result: `0` vulnerabilities.

## 6. Centralized `VITE_API_BASE_URL` (`frontend/src/api/client.js`)
Locally, Vite proxies `/api/...` to `http://127.0.0.1:8000/...`. In production, frontend and backend run on different domains. `resolveApiUrl(record.image_url)` strips a leading `/api` prefix and prepends `VITE_API_BASE_URL`, so historical images work in both local and deployed environments.

## 7. Code Splitting & Bundle Optimization
Using `React.lazy()` + `<Suspense>` in `App.jsx`, lazy-loading `ProbabilityChart`, and configuring `manualChunks` in `vite.config.js` keeps the initial app entry chunk down to **9.20 kB** (`3.56 kB` gzip). Recharts (`423.72 kB`) downloads only when a user opens the Dashboard or views a prediction chart.

## 8. Object URL Cleanup & Stale Request Guards (`AnalyzePage.jsx`)
- Only `useEffect([previewUrl])` calls `URL.revokeObjectURL()`, avoiding double-revocation and memory leaks when files are replaced or cleared.
- `requestIdRef` tags each upload request so a slow response for an earlier image never overwrites a newly selected image's UI.

## 9. Model Evaluation (`backend/evaluate.py`)
Run `python evaluate.py --data-dir path/to/test_set` to compute accuracy, precision, recall (sensitivity), specificity, macro F1-score, and the confusion matrix on an unseen labeled test dataset. Never confuse softmax confidence scores on one image with real clinical accuracy.

## 10. Why Authentication Wasn't Faked
Hardcoded API keys or dummy login screens only give a false sense of security. OptiScan keeps single-workspace prototype behavior and documents the real multi-user architecture (password hashing, `user_id` ownership checks, session/JWT auth) in `CODE_REVIEW_FIXES.md`.
