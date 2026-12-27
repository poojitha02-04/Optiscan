# OptiScan – Beginner-Friendly Learning Guide

This guide explains the changes made during the senior developer review in simple terms, so you can confidently understand and explain every part of your project.

---

## 1. Why `torch==2.6.0+cpu` Matters (`backend/requirements.txt`)

- A **CPU-only** PyTorch build (`torch==2.6.0+cpu`) is much smaller than the default GPU/CUDA build and is ideal for free/low-memory cloud servers like Render or Railway that do not have an NVIDIA GPU.
- The line `--extra-index-url https://download.pytorch.org/whl/cpu` tells `pip` where to find the `+cpu` build.
- Previously, a terminal command (`git diff backend/requirements.txt`) accidentally got pasted onto that line, breaking installs.

---

## 2. How Safe Model Loading Works (`backend/app/model.py`)

Think of loading a `.pth` model file like unpacking a suitcase from someone else:

1. **`weights_only=True`:** Only allows safe tensor numbers—never executes arbitrary Python code hidden in a pickle file.
2. **Exact Key Matching (no guessing by position!):** Previously, if checkpoint key names didn't match `RetinalDRCNN`, `_align_state_dict()` tried lining them up purely by order (`zip`). That's dangerous because two layers with the same shape could get swapped silently. Now:
   - Exact key names must match `RetinalDRCNN`.
   - The only allowed rename is stripping PyTorch's standard `"module."` prefix (used when training on multiple GPUs).
   - Every tensor's shape, floating-point type, and values (no `NaN` or `Inf`) are checked before calling `model.load_state_dict(..., strict=True)`.

---

## 3. Image Upload Security (`backend/app/main.py`)

Why isn't checking `.png` / `.jpg` enough? Because anyone can rename a giant file or a dangerous file to `retina.png`!

Our three-layer defense:
1. **Bounded streaming read (`_read_upload_bounded`):** Reads uploads 1 MB at a time and stops immediately if the file passes 15 MB, so huge uploads can't crash the server's RAM.
2. **Header checks before decoding:** `Image.open()` reads image metadata (`format`, `width`, `height`) without unpacking millions of pixels. We reject:
   - Disallowed formats (like a GIF renamed to `.png`).
   - Images wider or taller than **8192 px**.
   - Images with more than **40 million pixels**.
3. **Decompression-bomb protection:** Setting `Image.MAX_IMAGE_PIXELS` and turning `DecompressionBombWarning` into an error stops tiny compressed files that expand into gigabytes of memory.

And we return clean, safe messages (like `"Invalid, unsupported, or corrupted image file."`) instead of exposing internal server errors.

---

## 4. Why SQLite Needs Explicit Closing & WAL Mode (`backend/app/database.py`)

A super common Python gotcha:

```python
with sqlite3.connect("db.sqlite") as conn:
    ...
```

That commits or rolls back your changes, **but it does NOT close the database connection!** Over time, your server can leak open file handles.

Our new `_connection()` helper (a `@contextmanager`):
- Always commits on success, rolls back on error, and calls `conn.close()` in `finally`.
- Enables **WAL mode** (`PRAGMA journal_mode = WAL`), which lets reads and writes happen more smoothly at the same time.
- Sets `busy_timeout = 5000` so quick concurrent writes wait up to 5 seconds instead of failing immediately with `"database is locked"`.
- Adds **indexes** on `created_at` and `predicted_class` to speed up sorting and filtering as history grows.

Notice we kept the file name `backend/data/g_eye.db` so your 32 existing records are still right there! You can override the path anytime using the `OPTISCAN_DB_PATH` environment variable.

---

## 5. How `resolveApiUrl()` Fixes Deployed Image Previews (`frontend/src/api/client.js`)

In local development:
- Frontend runs at `http://localhost:5173`.
- Vite's proxy forwards `/api/history/32/image` → `http://127.0.0.1:8000/history/32/image`.

In production (e.g., Vercel + Render):
- Frontend runs at `https://optiscan-ryde.vercel.app`.
- Backend runs at `https://your-backend.onrender.com` (set in `VITE_API_BASE_URL`).
- If an `<img src="/api/history/32/image">` tag doesn't prepend `VITE_API_BASE_URL`, the browser asks **Vercel** for the image and gets a 404!

`resolveApiUrl(record.image_url)` fixes this cleanly:
- Strips the leading `/api` prefix from the backend's relative path.
- Prepends `VITE_API_BASE_URL` (which defaults to `/api` locally).
- Leaves full `http(s)://`, `blob:`, and `data:` URLs untouched.

---

## 6. React Code Splitting (Why the Bundle Dropped from 636 KB to 9 KB)

Before: Every visitor downloaded all 5 pages + the entire Recharts library upfront (**636.50 kB** in one JS file).

After:
- **`React.lazy()` + `<Suspense>`** in `App.jsx`: Each page downloads only when the user opens that route.
- **Lazy `ProbabilityChart`** in `PredictionDetailCard.jsx`: Recharts only loads when a chart is actually rendered.
- **`manualChunks`** in `vite.config.js`: Splits React, icons, and Recharts into separate cacheable chunks.

Result: The initial app entry chunk dropped from **636.50 kB** to **9.06 kB**!

---

## 7. Object URL Cleanup & Stale Request Protection (`AnalyzePage.jsx`)

When you preview a selected file with `URL.createObjectURL(file)`, the browser allocates memory for that temporary URL until you call `URL.revokeObjectURL(url)`.

Two clean React patterns we applied:
1. **Single cleanup owner:** Only the `useEffect([previewUrl])` cleanup function calls `URL.revokeObjectURL(previewUrl)`. Whenever `previewUrl` changes (new file selected, cleared, or component unmounted), React automatically cleans up the **previous** URL once.
2. **Stale request guard (`requestIdRef`):** Suppose you click "Analyze" on Image A (takes 2 seconds), then immediately switch to Image B before A finishes. Without `requestIdRef`, A's late response would pop up next to B's preview! Incrementing a counter on every selection/clear lets us safely ignore outdated responses.

---

## 8. Understanding the Evaluation Metrics (`backend/evaluate.py`)

When you run `python evaluate.py --data-dir path/to/test_set`, it computes:

- **Accuracy:** Overall percentage of test images classified correctly.
- **Precision:** When the model predicts stage *X*, how often is it actually *X*?
- **Recall (Sensitivity):** Out of all true stage *X* eyes, how many did the model catch? (Very important in medical screening so serious cases aren't missed!)
- **Specificity:** Out of all eyes that are *not* stage *X*, how many did the model correctly rule out?
- **Macro F1-Score:** Average balance of precision and recall across all 5 classes equally (useful when class sizes are imbalanced, like in the Kaggle DR dataset).
- **Confusion Matrix:** A 5×5 table showing true stage (rows) vs. predicted stage (columns), so you can see exactly which stages get confused with each other.

**Important:** Never confuse softmax scores on a single uploaded image with model accuracy—true metrics can only come from evaluating on a labeled test set that the model did **not** see during training.

---

## 9. Why Authentication Was Documented Instead of Faked

Right now OptiScan has no user accounts or login screen. Adding a fake hardcoded API key or skipping ownership checks would only *look* secure while actually being insecure. In `CODE_REVIEW_FIXES.md` (Phase 6), you have the real step-by-step architecture (password hashing, `user_id` ownership column, session/JWT auth, and scoped queries) for when you're ready to deploy OptiScan as a true multi-user app.
