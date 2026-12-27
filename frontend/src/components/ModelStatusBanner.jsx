import { AlertTriangle, RefreshCw, ServerCrash } from "lucide-react";

export default function ModelStatusBanner({ health, healthError, onRefresh }) {
  if (healthError) {
    return (
      <div className="rounded-2xl border border-rose-200 bg-rose-50/90 p-4 text-rose-900 shadow-sm">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex min-w-0 flex-1 items-start gap-3">
            <ServerCrash className="mt-0.5 h-5 w-5 shrink-0 text-rose-600" />
            <div className="min-w-0 flex-1 break-words">
              <h3 className="text-sm font-semibold">
                FastAPI Backend Unreachable
              </h3>
              <p className="mt-0.5 text-sm text-rose-700">
                Could not connect to the OptiScan backend service ({healthError}).
                Start the FastAPI server on port 8000 and retry.
              </p>
            </div>
          </div>
          {onRefresh && (
            <button
              type="button"
              onClick={onRefresh}
              className="inline-flex shrink-0 items-center gap-1.5 rounded-xl border border-rose-300 bg-white px-3.5 py-2 text-xs font-semibold text-rose-700 hover:bg-rose-100"
            >
              <RefreshCw className="h-3.5 w-3.5" />
              Retry Connection
            </button>
          )}
        </div>
      </div>
    );
  }

  if (health && !health.model_loaded) {
    return (
      <div className="rounded-2xl border border-amber-200 bg-amber-50/90 p-4 text-amber-950 shadow-sm">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
          <div className="flex min-w-0 flex-1 items-start gap-3">
            <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-amber-600" />
            <div className="min-w-0 flex-1 break-words">
              <h3 className="text-sm font-semibold">
                Model Setup Required: Place{" "}
                <code className="rounded bg-amber-100 px-1.5 py-0.5 font-mono text-xs">
                  dr_cnn_model.pth
                </code>
              </h3>
              <p className="mt-1 text-sm text-amber-900">{health.message}</p>
              <p className="mt-1.5 text-xs text-amber-800">
                Expected path:{" "}
                <code className="rounded bg-amber-100 px-1.5 py-0.5 font-mono">
                  backend/models/dr_cnn_model.pth
                </code>
                . OptiScan never generates simulated predictions.
              </p>
              {health.error && (
                <p className="mt-1.5 rounded-lg bg-amber-100/80 px-2.5 py-1.5 font-mono text-xs text-amber-950">
                  Load error: {health.error}
                </p>
              )}
            </div>
          </div>
          {onRefresh && (
            <button
              type="button"
              onClick={onRefresh}
              className="inline-flex shrink-0 items-center gap-1.5 rounded-xl border border-amber-300 bg-white px-3.5 py-2 text-xs font-semibold text-amber-900 hover:bg-amber-100"
            >
              <RefreshCw className="h-3.5 w-3.5" />
              Check Model File
            </button>
          )}
        </div>
      </div>
    );
  }

  return null;
}
