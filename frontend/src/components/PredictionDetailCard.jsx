import { lazy, Suspense } from "react";
import {
  BookOpen,
  Calendar,
  CheckCircle2,
  ClipboardCheck,
  FileImage,
  Loader2,
  Maximize2,
  UploadCloud,
} from "lucide-react";
import { resolveApiUrl } from "../api/client";
import {
  formatPercent,
  formatTimestamp,
  getClassMeta,
} from "../constants/drClasses";
import DisclaimerBox from "./DisclaimerBox";

const ProbabilityChart = lazy(() => import("./ProbabilityChart"));

export default function PredictionDetailCard({ record, previewUrl, onUploadAnother }) {
  if (!record) return null;

  const meta = getClassMeta(record.predicted_class);
  const displayImageUrl = previewUrl || resolveApiUrl(record.image_url) || null;
  const scorePct = Math.round(Number(record.confidence || 0) * 1000) / 10;

  return (
    <div className="space-y-6 animate-fade-up">
      <div className="medical-card overflow-hidden">
        {/* Header */}
        <div className="border-b border-slate-100 bg-gradient-to-r from-sky-50/80 via-white to-teal-50/80 px-6 py-5">
          <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-sky-700">
                <CheckCircle2 className="h-4 w-4 text-teal-600" />
                Diabetic Retinopathy Screening Result #{record.id}
              </div>
              <h2 className="mt-1 text-2xl font-bold text-slate-900">
                {meta.fullName}
              </h2>
              <p className="mt-1 text-sm text-slate-600">{meta.description}</p>
            </div>

            <div className="flex flex-col items-start sm:items-end">
              <span
                className={`inline-flex items-center gap-2 rounded-full border px-4 py-1.5 text-sm font-semibold ${meta.badgeBg}`}
              >
                <span className={`h-2.5 w-2.5 rounded-full ${meta.dotColor}`} />
                {meta.label} ({record.predicted_class})
              </span>
              <span className="mt-2 text-xs font-medium text-slate-600">
                Uncalibrated Model Score (Softmax):{" "}
                <strong className="font-mono text-sm text-slate-900">
                  {formatPercent(record.confidence)}
                </strong>
              </span>
            </div>
          </div>

          {/* Uncalibrated Score Bar */}
          <div className="mt-4">
            <div className="h-2.5 w-full overflow-hidden rounded-full bg-slate-200/80">
              <div
                className="h-full rounded-full transition-all duration-500"
                style={{
                  width: `${Math.min(100, Math.max(0, scorePct))}%`,
                  backgroundColor: meta.barColor,
                }}
              />
            </div>
          </div>
        </div>

        {/* Main Grid */}
        <div className="grid gap-6 p-6 lg:grid-cols-12">
          {/* Left column: Uploaded Image + Metadata + Class Explanation */}
          <div className="space-y-4 lg:col-span-5">
            {displayImageUrl ? (
              <div className="overflow-hidden rounded-2xl border border-slate-200 bg-slate-950">
                <img
                  src={displayImageUrl}
                  alt={`Retinal fundus upload ${record.filename}`}
                  className="mx-auto max-h-72 w-full object-contain"
                />
              </div>
            ) : (
              <div className="flex h-56 flex-col items-center justify-center rounded-2xl border border-dashed border-slate-200 bg-slate-50 p-6 text-center">
                <FileImage className="h-10 w-10 text-sky-600/80" />
                <p className="mt-2 text-sm font-semibold text-slate-800">
                  {record.filename}
                </p>
                <p className="mt-1 text-xs text-slate-500">
                  Image preview not stored for this legacy record
                </p>
              </div>
            )}

            <div className="grid grid-cols-1 gap-2.5 rounded-xl border border-slate-100 bg-slate-50 p-4 text-xs text-slate-600">
              <div className="flex items-center justify-between gap-2">
                <span className="flex items-center gap-1.5 font-medium text-slate-500">
                  <FileImage className="h-3.5 w-3.5" />
                  Filename
                </span>
                <span className="truncate font-mono font-semibold text-slate-800">
                  {record.filename}
                </span>
              </div>
              {record.image_width && record.image_height && (
                <div className="flex items-center justify-between gap-2">
                  <span className="flex items-center gap-1.5 font-medium text-slate-500">
                    <Maximize2 className="h-3.5 w-3.5" />
                    Original Resolution
                  </span>
                  <span className="font-mono font-semibold text-slate-800">
                    {record.image_width} × {record.image_height} px (resized to
                    224×224)
                  </span>
                </div>
              )}
              <div className="flex items-center justify-between gap-2">
                <span className="flex items-center gap-1.5 font-medium text-slate-500">
                  <Calendar className="h-3.5 w-3.5" />
                  Screened At
                </span>
                <span className="font-medium text-slate-800">
                  {formatTimestamp(record.created_at)}
                </span>
              </div>
            </div>

            {/* Educational explanation of predicted DR class */}
            <div className="space-y-3 rounded-2xl border border-slate-200 bg-slate-50/70 p-4">
              <div>
                <h3 className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-sky-700">
                  <BookOpen className="h-3.5 w-3.5" />
                  About {meta.label}
                </h3>
                <p className="mt-1.5 text-xs leading-relaxed text-slate-600">
                  {meta.educationalDetail}
                </p>
              </div>

              <div className="border-t border-slate-200/80 pt-3">
                <h4 className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-teal-700">
                  <ClipboardCheck className="h-3.5 w-3.5" />
                  Recommended Next Steps
                </h4>
                <p className="mt-1.5 text-xs leading-relaxed text-slate-600">
                  {meta.guidance}
                </p>
              </div>
            </div>

            {onUploadAnother && (
              <button
                type="button"
                onClick={onUploadAnother}
                className="inline-flex w-full items-center justify-center gap-2 rounded-xl border border-sky-200 bg-sky-50 px-4 py-3 text-sm font-semibold text-sky-800 transition-colors hover:bg-sky-100"
              >
                <UploadCloud className="h-4 w-4" />
                Upload Another Image
              </button>
            )}
          </div>

          {/* Right column: Uncalibrated 5-class softmax scores */}
          <div className="lg:col-span-7">
            <h3 className="text-sm font-semibold uppercase tracking-wider text-slate-500">
              Five-Class Softmax Distribution (Uncalibrated Model Scores)
            </h3>
            <p className="mt-0.5 text-xs text-slate-500">
              Raw uncalibrated softmax scores across all five Diabetic
              Retinopathy classes; not calibrated clinical probabilities.
            </p>
            <div className="mt-4">
              <Suspense
                fallback={
                  <div className="flex h-56 items-center justify-center gap-2 rounded-xl border border-slate-100 bg-slate-50 text-xs text-slate-500">
                    <Loader2 className="h-4 w-4 animate-spin text-sky-600" />
                    Loading chart...
                  </div>
                }
              >
                <ProbabilityChart
                  probabilities={record.probabilities}
                  predictedClass={record.predicted_class}
                />
              </Suspense>
            </div>
          </div>
        </div>
      </div>

      <DisclaimerBox text={record.disclaimer} />
    </div>
  );
}
