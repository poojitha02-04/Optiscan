import { useEffect, useRef, useState } from "react";
import {
  AlertCircle,
  FileImage,
  Loader2,
  ScanEye,
  Trash2,
  UploadCloud,
} from "lucide-react";
import { predictImage } from "../api/client";
import ModelStatusBanner from "../components/ModelStatusBanner";
import PredictionDetailCard from "../components/PredictionDetailCard";

const ALLOWED_EXTENSIONS = [".png", ".jpg", ".jpeg", ".bmp", ".webp", ".tif", ".tiff"];
const MAX_SIZE_BYTES = 15 * 1024 * 1024;

function validateImageFile(file) {
  if (!file) return "Please select an image file.";
  const lower = file.name.toLowerCase();
  const hasAllowedExt = ALLOWED_EXTENSIONS.some((ext) => lower.endsWith(ext));
  const isImageMime = file.type ? file.type.startsWith("image/") : hasAllowedExt;

  if (!hasAllowedExt || !isImageMime) {
    return `Unsupported file format. Please upload one of: ${ALLOWED_EXTENSIONS.join(", ")}.`;
  }
  if (file.size === 0) {
    return "The selected file is empty.";
  }
  if (file.size > MAX_SIZE_BYTES) {
    return "File exceeds the 15 MB upload limit.";
  }
  return null;
}

export default function AnalyzePage({ health, healthError, onRefreshHealth }) {
  const inputRef = useRef(null);
  const requestIdRef = useRef(0);
  const isMountedRef = useRef(true);
  const [selectedFile, setSelectedFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState(null);
  const [dragActive, setDragActive] = useState(false);
  const [validationError, setValidationError] = useState(null);
  const [apiError, setApiError] = useState(null);
  const [analyzing, setAnalyzing] = useState(false);
  const [result, setResult] = useState(null);

  useEffect(() => {
    isMountedRef.current = true;
    return () => {
      isMountedRef.current = false;
      requestIdRef.current += 1;
    };
  }, []);

  // Single source of truth for object URL lifecycle:
  // revokes the previous URL whenever previewUrl changes or on unmount.
  useEffect(() => {
    if (!previewUrl) return undefined;
    return () => {
      URL.revokeObjectURL(previewUrl);
    };
  }, [previewUrl]);

  const handleFileSelection = (file) => {
    // Invalidate any in-flight request so stale responses never overwrite new state.
    requestIdRef.current += 1;
    setAnalyzing(false);
    setApiError(null);
    setResult(null);

    const err = validateImageFile(file);
    if (err) {
      setValidationError(err);
      setSelectedFile(null);
      setPreviewUrl(null);
      if (inputRef.current) {
        inputRef.current.value = "";
      }
      return;
    }

    setValidationError(null);
    setSelectedFile(file);
    setPreviewUrl(URL.createObjectURL(file));
  };

  const handleDrop = (event) => {
    event.preventDefault();
    event.stopPropagation();
    setDragActive(false);
    const dropped = event.dataTransfer?.files?.[0];
    if (dropped) {
      handleFileSelection(dropped);
    }
  };

  const handleClear = () => {
    requestIdRef.current += 1;
    setAnalyzing(false);
    setSelectedFile(null);
    setValidationError(null);
    setApiError(null);
    setResult(null);
    setPreviewUrl(null);
    if (inputRef.current) {
      inputRef.current.value = "";
    }
  };

  const handleAnalyze = async () => {
    if (!selectedFile) return;
    const currentRequestId = requestIdRef.current + 1;
    requestIdRef.current = currentRequestId;
    setAnalyzing(true);
    setApiError(null);

    try {
      const prediction = await predictImage(selectedFile);
      if (!isMountedRef.current || requestIdRef.current !== currentRequestId) {
        return;
      }
      setResult(prediction);
      onRefreshHealth?.();
    } catch (err) {
      if (!isMountedRef.current || requestIdRef.current !== currentRequestId) {
        return;
      }
      setApiError(err.message || "Failed to analyze retinal image.");
      onRefreshHealth?.();
    } finally {
      if (isMountedRef.current && requestIdRef.current === currentRequestId) {
        setAnalyzing(false);
      }
    }
  };

  const formatBytes = (bytes) => {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
  };

  return (
    <div className="space-y-8 animate-fade-up">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl">
          Screen Retinal Fundus Image
        </h1>
        <p className="mt-1 text-sm text-slate-600">
          Upload a retinal fundus photograph to evaluate Diabetic Retinopathy
          stages using the trained PyTorch CNN model.
        </p>
      </div>

      <ModelStatusBanner
        health={health}
        healthError={healthError}
        onRefresh={onRefreshHealth}
      />

      {/* Upload Card */}
      <div className="medical-card p-6 sm:p-8">
        <div
          onDragEnter={(e) => {
            e.preventDefault();
            setDragActive(true);
          }}
          onDragOver={(e) => {
            e.preventDefault();
            setDragActive(true);
          }}
          onDragLeave={(e) => {
            e.preventDefault();
            setDragActive(false);
          }}
          onDrop={handleDrop}
          onClick={() => inputRef.current?.click()}
          role="button"
          tabIndex={0}
          onKeyDown={(e) => {
            if (e.key === "Enter" || e.key === " ") inputRef.current?.click();
          }}
          className={`flex cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed px-6 py-10 text-center transition-all ${
            dragActive
              ? "border-teal-500 bg-teal-50/70"
              : "border-slate-300 bg-slate-50/60 hover:border-sky-400 hover:bg-sky-50/40"
          }`}
        >
          <input
            ref={inputRef}
            type="file"
            accept={ALLOWED_EXTENSIONS.join(",")}
            className="hidden"
            onChange={(e) => {
              const file = e.target.files?.[0];
              if (file) handleFileSelection(file);
            }}
          />

          <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-sky-100 text-sky-700">
            <UploadCloud className="h-7 w-7" />
          </div>

          <h2 className="mt-4 text-base font-semibold text-slate-900">
            Drag and drop a retinal fundus image here
          </h2>
          <p className="mt-1 text-sm text-slate-500">
            or <span className="font-semibold text-sky-600">browse files</span>{" "}
            from your computer
          </p>
          <p className="mt-2 text-xs text-slate-400">
            Supported: PNG, JPG, JPEG, WebP, BMP, TIFF (max 15 MB)
          </p>
        </div>

        {validationError && (
          <div className="mt-4 flex items-center gap-2.5 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">
            <AlertCircle className="h-4 w-4 shrink-0 text-rose-600" />
            <span>{validationError}</span>
          </div>
        )}

        {apiError && (
          <div className="mt-4 flex items-center gap-2.5 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">
            <AlertCircle className="h-4 w-4 shrink-0 text-rose-600" />
            <span>{apiError}</span>
          </div>
        )}

        {/* Preview & Action Bar */}
        {selectedFile && previewUrl && (
          <div className="mt-6 grid items-center gap-6 rounded-2xl border border-slate-200 bg-slate-50/70 p-5 md:grid-cols-12">
            <div className="overflow-hidden rounded-xl border border-slate-200 bg-slate-950 md:col-span-4">
              <img
                src={previewUrl}
                alt="Selected retinal fundus preview"
                className="mx-auto max-h-56 w-full object-contain"
              />
            </div>

            <div className="space-y-4 md:col-span-8">
              <div className="flex items-start justify-between gap-4">
                <div>
                  <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-sky-700">
                    <FileImage className="h-3.5 w-3.5" />
                    Ready for Diabetic Retinopathy Screening
                  </div>
                  <p className="mt-1 break-all text-base font-bold text-slate-900">
                    {selectedFile.name}
                  </p>
                  <p className="mt-0.5 text-xs text-slate-500">
                    Size: {formatBytes(selectedFile.size)} • Preprocessing:
                    224×224 RGB [0, 1] Tensor
                  </p>
                </div>

                <button
                  type="button"
                  onClick={handleClear}
                  disabled={analyzing}
                  className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs font-semibold text-slate-600 hover:bg-slate-100 disabled:opacity-50"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                  Clear
                </button>
              </div>

              <div className="flex flex-wrap items-center gap-3">
                <button
                  type="button"
                  onClick={handleAnalyze}
                  disabled={analyzing || Boolean(healthError)}
                  className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-sky-600 to-teal-600 px-6 py-3 text-sm font-semibold text-white shadow-sm transition-all hover:from-sky-700 hover:to-teal-700 disabled:cursor-not-allowed disabled:opacity-60"
                >
                  {analyzing ? (
                    <>
                      <Loader2 className="h-4 w-4 animate-spin" />
                      Analyzing with DR CNN...
                    </>
                  ) : (
                    <>
                      <ScanEye className="h-4 w-4" />
                      Analyze Image
                    </>
                  )}
                </button>
              </div>
            </div>
          </div>
        )}
      </div>

      {/* DR Prediction Result */}
      {result && (
        <PredictionDetailCard
          record={result}
          previewUrl={previewUrl}
          onUploadAnother={handleClear}
        />
      )}
    </div>
  );
}
