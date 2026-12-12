import { useCallback, useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  History,
  RefreshCw,
  ScanEye,
  Search,
} from "lucide-react";
import { fetchHistory } from "../api/client";
import {
  DR_CLASS_ORDER,
  formatPercent,
  formatTimestamp,
  getClassMeta,
} from "../constants/drClasses";

export default function HistoryPage() {
  const [items, setItems] = useState([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [searchTerm, setSearchTerm] = useState("");
  const [classFilter, setClassFilter] = useState("ALL");

  const loadHistory = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await fetchHistory(200, 0);
      setItems(data.items || []);
      setTotal(data.total || 0);
    } catch (err) {
      setError(err.message || "Could not load prediction history.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadHistory();
  }, [loadHistory]);

  const filteredItems = useMemo(() => {
    return items.filter((item) => {
      const matchesClass =
        classFilter === "ALL" || item.predicted_class === classFilter;
      const matchesSearch =
        !searchTerm.trim() ||
        item.filename.toLowerCase().includes(searchTerm.trim().toLowerCase()) ||
        String(item.id).includes(searchTerm.trim());
      return matchesClass && matchesSearch;
    });
  }, [items, searchTerm, classFilter]);

  return (
    <div className="space-y-6 animate-fade-up">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl">
            Prediction History
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Browse all saved Diabetic Retinopathy screening records from SQLite (
            {total} total).
          </p>
        </div>

        <div className="flex items-center gap-2.5">
          <button
            type="button"
            onClick={loadHistory}
            disabled={loading}
            className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-4 py-2.5 text-sm font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-60"
          >
            <RefreshCw className={`h-4 w-4 ${loading ? "animate-spin" : ""}`} />
            Refresh
          </button>
          <Link
            to="/analyze"
            className="inline-flex items-center gap-2 rounded-xl bg-sky-600 px-4 py-2.5 text-sm font-semibold text-white shadow-sm hover:bg-sky-700"
          >
            <ScanEye className="h-4 w-4" />
            New Scan
          </Link>
        </div>
      </div>

      {/* Filters */}
      <div className="medical-card flex flex-col gap-3 p-4 sm:flex-row sm:items-center sm:justify-between">
        <div className="relative flex-1">
          <Search className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
          <input
            type="text"
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            placeholder="Filter by filename or record ID..."
            className="w-full rounded-xl border border-slate-200 bg-slate-50 py-2.5 pl-10 pr-4 text-sm text-slate-900 placeholder:text-slate-400 focus:border-sky-500 focus:bg-white focus:outline-none"
          />
        </div>

        <select
          value={classFilter}
          onChange={(e) => setClassFilter(e.target.value)}
          className="rounded-xl border border-slate-200 bg-slate-50 px-4 py-2.5 text-sm font-medium text-slate-700 focus:border-sky-500 focus:bg-white focus:outline-none"
        >
          <option value="ALL">All DR Classes</option>
          {DR_CLASS_ORDER.map((cls) => (
            <option key={cls} value={cls}>
              {getClassMeta(cls).label} ({cls})
            </option>
          ))}
        </select>
      </div>

      {error && (
        <div className="rounded-2xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800">
          {error}
        </div>
      )}

      {/* Records Table */}
      <div className="medical-card overflow-hidden">
        {loading ? (
          <div className="p-10 text-center text-sm text-slate-500">
            Loading prediction records...
          </div>
        ) : filteredItems.length === 0 ? (
          <div className="flex flex-col items-center justify-center p-12 text-center">
            <History className="h-10 w-10 text-slate-300" />
            <p className="mt-3 text-base font-semibold text-slate-800">
              No matching prediction records
            </p>
            <p className="mt-1 text-sm text-slate-500">
              {items.length === 0
                ? "Screen a retinal fundus image to create your first record."
                : "Try clearing your search or class filter."}
            </p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-100 text-left text-sm">
              <thead className="bg-slate-50/80 text-xs font-semibold uppercase tracking-wider text-slate-500">
                <tr>
                  <th className="px-6 py-3.5">ID</th>
                  <th className="px-6 py-3.5">Image Filename</th>
                  <th className="px-6 py-3.5">Predicted DR Class</th>
                  <th className="px-6 py-3.5">Uncalibrated Score</th>
                  <th className="px-6 py-3.5">Timestamp</th>
                  <th className="px-6 py-3.5 text-right">Record</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 bg-white">
                {filteredItems.map((record) => {
                  const meta = getClassMeta(record.predicted_class);
                  return (
                    <tr
                      key={record.id}
                      className="transition-colors hover:bg-slate-50/80"
                    >
                      <td className="px-6 py-4 font-mono text-xs text-slate-500">
                        #{record.id}
                      </td>
                      <td className="max-w-xs truncate px-6 py-4 font-medium text-slate-900">
                        {record.filename}
                      </td>
                      <td className="px-6 py-4">
                        <span
                          className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-semibold ${meta.badgeBg}`}
                        >
                          <span
                            className={`h-1.5 w-1.5 rounded-full ${meta.dotColor}`}
                          />
                          {meta.label}
                        </span>
                      </td>
                      <td className="px-6 py-4 font-mono font-semibold text-slate-800">
                        {formatPercent(record.confidence)}
                      </td>
                      <td className="px-6 py-4 text-xs text-slate-500">
                        {formatTimestamp(record.created_at)}
                      </td>
                      <td className="px-6 py-4 text-right">
                        <Link
                          to={`/history/${record.id}`}
                          className="inline-flex items-center gap-1 font-semibold text-sky-600 hover:text-sky-700"
                        >
                          Inspect
                          <ArrowRight className="h-3.5 w-3.5" />
                        </Link>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
