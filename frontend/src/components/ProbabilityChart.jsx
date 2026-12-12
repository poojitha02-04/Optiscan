import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  DR_CLASS_ORDER,
  formatPercent,
  getClassMeta,
} from "../constants/drClasses";

export default function ProbabilityChart({ probabilities = {}, predictedClass }) {
  const chartData = DR_CLASS_ORDER.map((cls) => {
    const meta = getClassMeta(cls);
    const prob = Number(probabilities[cls] || 0);
    return {
      key: cls,
      name: meta.label,
      probabilityPct: Number((prob * 100).toFixed(2)),
      rawProb: prob,
      color: meta.barColor,
      isPredicted: cls === predictedClass,
    };
  });

  return (
    <div className="space-y-4">
      <div className="h-56 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart
            data={chartData}
            layout="vertical"
            margin={{ top: 4, right: 24, left: 16, bottom: 4 }}
          >
            <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" horizontal={false} />
            <XAxis
              type="number"
              domain={[0, 100]}
              tickFormatter={(v) => `${v}%`}
              tick={{ fontSize: 12, fill: "#64748b" }}
            />
            <YAxis
              type="category"
              dataKey="name"
              width={112}
              tick={{ fontSize: 12, fill: "#334155", fontWeight: 500 }}
            />
            <Tooltip
              formatter={(value) => [
                `${Number(value).toFixed(2)}%`,
                "Uncalibrated Softmax Score",
              ]}
              contentStyle={{
                borderRadius: "12px",
                border: "1px solid #e2e8f0",
                boxShadow: "0 4px 12px rgba(15,23,42,0.08)",
              }}
            />
            <Bar dataKey="probabilityPct" radius={[0, 8, 8, 0]} barSize={20}>
              {chartData.map((entry) => (
                <Cell
                  key={entry.key}
                  fill={entry.color}
                  fillOpacity={entry.isPredicted ? 1 : 0.45}
                />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>

      {/* Exact numeric softmax scores for all 5 DR classes */}
      <div className="space-y-2">
        {chartData.map((row) => (
          <div
            key={row.key}
            className={`flex items-center justify-between rounded-xl border px-3.5 py-2 text-sm ${
              row.isPredicted
                ? "border-sky-200 bg-sky-50/70 font-semibold text-slate-900"
                : "border-slate-100 bg-slate-50/70 text-slate-700"
            }`}
          >
            <div className="flex items-center gap-2.5">
              <span
                className="h-2.5 w-2.5 rounded-full"
                style={{ backgroundColor: row.color }}
              />
              <span>{row.name}</span>
              <span className="font-mono text-xs text-slate-400">
                ({row.key})
              </span>
            </div>
            <span className="font-mono text-sm">
              {formatPercent(row.rawProb)}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}
