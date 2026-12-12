import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Activity,
  ArrowRight,
  BarChart3,
  Clock,
  Eye,
  RefreshCw,
  ScanEye,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { fetchHistory } from "../api/client";
import DisclaimerBox from "../components/DisclaimerBox";
import ModelStatusBanner from "../components/ModelStatusBanner";
import {
  DR_CLASS_ORDER,
  formatPercent,
  formatTimestamp,
  getClassMeta,
} from "../constants/drClasses";

export default function DashboardPage({ health, healthError, onRefreshHealth }) {
  const [historyData, setHistoryData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const loadDashboard = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetchHistory(50, 0);
      setHistoryData(res);
    } catch (err) {
      setError(err.message || "Failed to load dashboard data.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadDashboard();
  }, [loadDashboard]);

  const distributionData = DR_CLASS_ORDER.map((cls) => {
    const meta = getClassMeta(cls);
    const count = historyData?.class_distribution?.[cls] ?? 0;
    return {
      key: cls,
      name: meta.label,
      count,
      color: meta.barColor,
    };
  });

  const nonZeroPieData = distributionData.filter((d) => d.count > 0);
  const recentItems = historyData?.items?.slice(0, 6) || [];
  const latestItem = recentItems[0] || null;

  return (
    <div className="space-y-8 animate-fade-up">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl">
            Diabetic Retinopathy Dashboard
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Summary of analyzed retinal fundus scans, DR class distribution, and
            recent predictions.
          </p>
        </div>

        <div className="flex items-center gap-2.5">
          <button
            type="button"
            onClick={() => {
              loadDashboard();
              onRefreshHealth?.();
            }}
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
            Screen New Image
          </Link>
        </div>
      </div>

      <ModelStatusBanner
        health={health}
        healthError={healthError}
        onRefresh={onRefreshHealth}
      />

      {error && (
        <div className="rounded-2xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800">
          {error}
        </div>
      )}

      {/* KPI Cards */}
      <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
        <div className="medical-card p-5">
          <div className="flex items-center justify-between text-slate-500">
            <span className="text-xs font-semibold uppercase tracking-wider">
              Total Images Analyzed
            </span>
            <Eye className="h-4 w-4 text-sky-600" />
          </div>
          <p className="mt-3 text-3xl font-extrabold text-slate-900">
            {loading ? "—" : historyData?.total ?? 0}
          </p>
        </div>

        <div className="medical-card p-5">
          <div className="flex items-center justify-between text-slate-500">
            <span className="text-xs font-semibold uppercase tracking-wider">
              Mean Uncalibrated Score
            </span>
            <Activity className="h-4 w-4 text-teal-600" />
          </div>
          <p className="mt-3 text-3xl font-extrabold text-slate-900">
            {loading
              ? "—"
              : historyData?.total > 0
              ? formatPercent(historyData.average_confidence)
              : "0.00%"}
          </p>
          <p className="mt-1 text-xs text-slate-500">
            Mean top-class softmax score
          </p>
        </div>

        <div className="medical-card p-5">
          <div className="flex items-center justify-between text-slate-500">
            <span className="text-xs font-semibold uppercase tracking-wider">
              Latest Prediction
            </span>
            <BarChart3 className="h-4 w-4 text-sky-600" />
          </div>
          <p className="mt-3 text-xl font-bold text-slate-900">
            {loading
              ? "—"
              : latestItem
              ? getClassMeta(latestItem.predicted_class).label
              : "No scans yet"}
          </p>
        </div>

        <div className="medical-card p-5">
          <div className="flex items-center justify-between text-slate-500">
            <span className="text-xs font-semibold uppercase tracking-wider">
              Last Screening Time
            </span>
            <Clock className="h-4 w-4 text-teal-600" />
          </div>
          <p className="mt-3 text-base font-bold text-slate-900">
            {loading
              ? "—"
              : latestItem
              ? formatTimestamp(latestItem.created_at)
              : "—"}
          </p>
        </div>
      </div>

      {/* Charts */}
      <div className="grid gap-6 lg:grid-cols-12">
        <div className="medical-card p-6 lg:col-span-7">
          <div className="mb-4">
            <h2 className="text-base font-bold text-slate-900">
              DR Class Distribution
            </h2>
            <p className="text-xs text-slate-500">
              Prediction counts across all five Diabetic Retinopathy classes
            </p>
          </div>

          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={distributionData}
                margin={{ top: 10, right: 16, left: -12, bottom: 10 }}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
                <XAxis
                  dataKey="name"
                  tick={{ fontSize: 12, fill: "#475569" }}
                />
                <YAxis
                  allowDecimals={false}
                  tick={{ fontSize: 12, fill: "#64748b" }}
                />
                <Tooltip
                  formatter={(value) => [value, "Scans"]}
                  contentStyle={{
                    borderRadius: "12px",
                    border: "1px solid #e2e8f0",
                  }}
                />
                <Bar dataKey="count" radius={[8, 8, 0, 0]} barSize={38}>
                  {distributionData.map((entry) => (
                    <Cell key={entry.key} fill={entry.color} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="medical-card p-6 lg:col-span-5">
          <h2 className="text-base font-bold text-slate-900">
            Category Share
          </h2>
          <p className="text-xs text-slate-500">
            Proportion of analyzed images per DR stage
          </p>

          {nonZeroPieData.length === 0 ? (
            <div className="flex h-72 flex-col items-center justify-center text-center text-sm text-slate-500">
              <p>No prediction history recorded yet.</p>
              <Link
                to="/analyze"
                className="mt-3 inline-flex items-center gap-1.5 font-semibold text-sky-600 hover:text-sky-700"
              >
                Screen your first fundus image
                <ArrowRight className="h-4 w-4" />
              </Link>
            </div>
          ) : (
            <div className="h-72 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={nonZeroPieData}
                    dataKey="count"
                    nameKey="name"
                    cx="50%"
                    cy="50%"
                    innerRadius={52}
                    outerRadius={88}
                    paddingAngle={3}
                  >
                    {nonZeroPieData.map((entry) => (
                      <Cell key={entry.key} fill={entry.color} />
                    ))}
                  </Pie>
                  <Tooltip
                    formatter={(value, name) => [`${value} scans`, name]}
                    contentStyle={{
                      borderRadius: "12px",
                      border: "1px solid #e2e8f0",
                    }}
                  />
                </PieChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>
      </div>

      {/* Recent Predictions */}
      <div className="medical-card overflow-hidden">
        <div className="flex items-center justify-between border-b border-slate-100 px-6 py-4">
          <div>
            <h2 className="text-base font-bold text-slate-900">
              Recent Predictions
            </h2>
            <p className="text-xs text-slate-500">
              Latest Diabetic Retinopathy screenings saved in SQLite
            </p>
          </div>
          <Link
            to="/history"
            className="inline-flex items-center gap-1 text-sm font-semibold text-sky-600 hover:text-sky-700"
          >
            View All History
            <ArrowRight className="h-4 w-4" />
          </Link>
        </div>

        {recentItems.length === 0 ? (
          <div className="p-8 text-center text-sm text-slate-500">
            No predictions yet. Go to{" "}
            <Link to="/analyze" className="font-semibold text-sky-600 underline">
              Screen Image
            </Link>{" "}
            to run your first screening.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-100 text-left text-sm">
              <thead className="bg-slate-50/80 text-xs font-semibold uppercase tracking-wider text-slate-500">
                <tr>
                  <th className="px-6 py-3">ID</th>
                  <th className="px-6 py-3">Filename</th>
                  <th className="px-6 py-3">Predicted Class</th>
                  <th className="px-6 py-3">Uncalibrated Score</th>
                  <th className="px-6 py-3">Timestamp</th>
                  <th className="px-6 py-3 text-right">Details</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 bg-white">
                {recentItems.map((item) => {
                  const meta = getClassMeta(item.predicted_class);
                  return (
                    <tr
                      key={item.id}
                      className="transition-colors hover:bg-slate-50/80"
                    >
                      <td className="px-6 py-3.5 font-mono text-xs text-slate-500">
                        #{item.id}
                      </td>
                      <td className="max-w-xs truncate px-6 py-3.5 font-medium text-slate-900">
                        {item.filename}
                      </td>
                      <td className="px-6 py-3.5">
                        <span
                          className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-semibold ${meta.badgeBg}`}
                        >
                          <span
                            className={`h-1.5 w-1.5 rounded-full ${meta.dotColor}`}
                          />
                          {meta.label}
                        </span>
                      </td>
                      <td className="px-6 py-3.5 font-mono text-slate-700">
                        {formatPercent(item.confidence)}
                      </td>
                      <td className="px-6 py-3.5 text-xs text-slate-500">
                        {formatTimestamp(item.created_at)}
                      </td>
                      <td className="px-6 py-3.5 text-right">
                        <Link
                          to={`/history/${item.id}`}
                          className="font-semibold text-sky-600 hover:text-sky-700"
                        >
                          View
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

      <DisclaimerBox />
    </div>
  );
}
