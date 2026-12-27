import { useState } from "react";
import { Link, NavLink } from "react-router-dom";
import {
  Activity,
  Eye,
  History,
  LayoutDashboard,
  Menu,
  ScanEye,
  X,
} from "lucide-react";

const NAV_ITEMS = [
  { to: "/", label: "Overview", icon: Eye, end: true },
  { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { to: "/analyze", label: "Screen Image", icon: ScanEye },
  { to: "/history", label: "History", icon: History },
];

export default function Navbar({ health, healthError }) {
  const [mobileOpen, setMobileOpen] = useState(false);

  let statusDot = "bg-slate-400";
  let statusText = "Checking API...";
  let statusStyle = "bg-slate-100 text-slate-700 border-slate-200";

  if (healthError) {
    statusDot = "bg-rose-500";
    statusText = "Backend Offline";
    statusStyle = "bg-rose-50 text-rose-700 border-rose-200";
  } else if (health) {
    if (health.model_loaded) {
      statusDot = "bg-teal-500";
      statusText = "DR Model Ready";
      statusStyle = "bg-teal-50 text-teal-700 border-teal-200";
    } else {
      statusDot = "bg-amber-500";
      statusText = "Model Missing";
      statusStyle = "bg-amber-50 text-amber-800 border-amber-200";
    }
  }

  return (
    <header className="sticky top-0 z-40 border-b border-slate-200/80 bg-white/90 backdrop-blur-md">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3 sm:px-6 lg:px-8">
        <Link to="/" className="flex items-center gap-3 group">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-sky-600 to-teal-500 text-white shadow-sm transition-transform group-hover:scale-105">
            <Eye className="h-5 w-5" />
          </div>
          <div>
            <span className="text-lg font-bold tracking-tight text-slate-900">
              OptiScan
            </span>
            <p className="hidden text-xs font-medium text-slate-500 sm:block">
              Diabetic Retinopathy Screening System
            </p>
          </div>
        </Link>

        {/* Desktop Nav */}
        <nav className="hidden items-center gap-1 md:flex">
          {NAV_ITEMS.map(({ to, label, icon: Icon, end }) => (
            <NavLink
              key={to}
              to={to}
              end={end}
              className={({ isActive }) =>
                `flex items-center gap-2 rounded-xl px-3.5 py-2 text-sm font-medium transition-colors ${
                  isActive
                    ? "bg-sky-50 text-sky-700"
                    : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
                }`
              }
            >
              <Icon className="h-4 w-4" />
              {label}
            </NavLink>
          ))}
        </nav>

        <div className="flex items-center gap-3">
          <div
            className={`hidden items-center gap-2 rounded-full border px-3 py-1.5 text-xs font-semibold sm:flex ${statusStyle}`}
            title={health?.message || healthError || "API status"}
          >
            <span className={`h-2 w-2 rounded-full ${statusDot}`} />
            <Activity className="h-3.5 w-3.5 opacity-75" />
            <span>{statusText}</span>
          </div>

          <button
            type="button"
            onClick={() => setMobileOpen((prev) => !prev)}
            className="inline-flex items-center justify-center rounded-xl border border-slate-200 p-2 text-slate-600 hover:bg-slate-100 md:hidden"
            aria-label="Toggle navigation menu"
          >
            {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
        </div>
      </div>

      {/* Mobile Nav */}
      {mobileOpen && (
        <div className="border-t border-slate-200 bg-white px-4 py-3 md:hidden">
          <div className="flex flex-col gap-1">
            {NAV_ITEMS.map(({ to, label, icon: Icon, end }) => (
              <NavLink
                key={to}
                to={to}
                end={end}
                onClick={() => setMobileOpen(false)}
                className={({ isActive }) =>
                  `flex items-center gap-2.5 rounded-xl px-3 py-2.5 text-sm font-medium ${
                    isActive
                      ? "bg-sky-50 text-sky-700"
                      : "text-slate-600 hover:bg-slate-100"
                  }`
                }
              >
                <Icon className="h-4 w-4" />
                {label}
              </NavLink>
            ))}
          </div>
          <div
            className={`mt-3 inline-flex items-center gap-2 rounded-full border px-3 py-1.5 text-xs font-semibold ${statusStyle}`}
          >
            <span className={`h-2 w-2 rounded-full ${statusDot}`} />
            <span>{statusText}</span>
          </div>
        </div>
      )}
    </header>
  );
}
