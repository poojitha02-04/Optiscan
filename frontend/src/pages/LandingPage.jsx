import { Link } from "react-router-dom";
import {
  ArrowRight,
  Eye,
  History,
  LayoutDashboard,
  ScanEye,
  Sparkles,
} from "lucide-react";
import DisclaimerBox from "../components/DisclaimerBox";
import ModelStatusBanner from "../components/ModelStatusBanner";
import { getClassMeta } from "../constants/drClasses";

const SCREENING_STAGES = ["No_DR", "Mild", "Moderate", "Severe", "Proliferate_DR"];

export default function LandingPage({ health, healthError, onRefreshHealth }) {
  return (
    <div className="space-y-10 animate-fade-up">
      <ModelStatusBanner
        health={health}
        healthError={healthError}
        onRefresh={onRefreshHealth}
      />

      {/* Hero Section */}
      <section className="relative overflow-hidden rounded-3xl border border-slate-200 bg-white p-8 shadow-sm sm:p-12">
        <div className="pointer-events-none absolute -right-24 -top-24 h-72 w-72 rounded-full bg-sky-100/70 blur-3xl" />
        <div className="pointer-events-none absolute -bottom-24 left-1/3 h-72 w-72 rounded-full bg-teal-100/60 blur-3xl" />

        <div className="relative grid items-center gap-10 lg:grid-cols-12">
          <div className="space-y-6 lg:col-span-7">
            <div className="inline-flex items-center gap-2 rounded-full border border-sky-200 bg-sky-50 px-3.5 py-1.5 text-xs font-semibold text-sky-800">
              <Eye className="h-3.5 w-3.5 text-teal-600" />
              Retinal Screening &amp; Research Workspace
            </div>

            <h1 className="text-3xl font-extrabold tracking-tight text-slate-900 sm:text-5xl">
              OptiScan – Diabetic Retinopathy{" "}
              <span className="bg-gradient-to-r from-sky-600 to-teal-600 bg-clip-text text-transparent">
                Screening System
              </span>
            </h1>

            <p className="max-w-2xl text-base leading-relaxed text-slate-600 sm:text-lg">
              Upload retinal fundus photographs to screen for diabetic
              retinopathy across five severity stages, review uncalibrated model
              scores, and track past screenings in one clean healthcare
              dashboard.
            </p>

            <div className="flex flex-wrap items-center gap-3.5 pt-1">
              <Link
                to="/analyze"
                className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-sky-600 to-teal-600 px-6 py-3.5 text-sm font-semibold text-white shadow-sm transition-all hover:from-sky-700 hover:to-teal-700 hover:shadow-md"
              >
                <ScanEye className="h-4 w-4" />
                Get Started
                <ArrowRight className="h-4 w-4" />
              </Link>

              <Link
                to="/dashboard"
                className="inline-flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-5 py-3.5 text-sm font-semibold text-slate-700 transition-colors hover:bg-slate-50"
              >
                <LayoutDashboard className="h-4 w-4 text-sky-600" />
                Open Dashboard
              </Link>
            </div>
          </div>

          {/* Screening Categories Card */}
          <div className="lg:col-span-5">
            <div className="rounded-2xl border border-slate-200 bg-slate-50/80 p-6">
              <div className="flex items-center justify-between border-b border-slate-200 pb-4">
                <div>
                  <p className="text-xs font-semibold uppercase tracking-wider text-sky-700">
                    Screening Categories
                  </p>
                  <h2 className="mt-0.5 text-base font-bold text-slate-900">
                    Five Diabetic Retinopathy Stages
                  </h2>
                </div>
                <span className="inline-flex items-center gap-1.5 rounded-full border border-teal-200 bg-teal-50 px-2.5 py-1 text-xs font-semibold text-teal-700">
                  <Sparkles className="h-3.5 w-3.5" />
                  5 Stages
                </span>
              </div>

              <ul className="mt-4 space-y-2.5">
                {SCREENING_STAGES.map((stageKey) => {
                  const meta = getClassMeta(stageKey);
                  return (
                    <li
                      key={stageKey}
                      className="flex items-start gap-3 rounded-xl border border-slate-200/80 bg-white px-3.5 py-2.5"
                    >
                      <span
                        className={`mt-1.5 h-2.5 w-2.5 shrink-0 rounded-full ${meta.dotColor}`}
                      />
                      <div className="min-w-0">
                        <p className="text-sm font-semibold text-slate-900">
                          {meta.fullName}
                        </p>
                        <p className="text-xs text-slate-500">
                          {meta.description}
                        </p>
                      </div>
                    </li>
                  );
                })}
              </ul>
            </div>
          </div>
        </div>
      </section>

      {/* Quick Navigation Cards */}
      <section className="grid gap-5 md:grid-cols-3">
        <Link to="/analyze" className="medical-card-hover group p-6">
          <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-sky-50 text-sky-600">
            <ScanEye className="h-5 w-5" />
          </div>
          <h3 className="mt-4 flex items-center justify-between text-base font-semibold text-slate-900">
            Screen Fundus Image
            <ArrowRight className="h-4 w-4 text-slate-400 transition-transform group-hover:translate-x-1 group-hover:text-sky-600" />
          </h3>
          <p className="mt-1.5 text-sm leading-relaxed text-slate-600">
            Upload a retinal image to view the predicted DR stage, uncalibrated
            softmax scores, and stage explanation.
          </p>
        </Link>

        <Link to="/dashboard" className="medical-card-hover group p-6">
          <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-teal-50 text-teal-600">
            <LayoutDashboard className="h-5 w-5" />
          </div>
          <h3 className="mt-4 flex items-center justify-between text-base font-semibold text-slate-900">
            Analytics Dashboard
            <ArrowRight className="h-4 w-4 text-slate-400 transition-transform group-hover:translate-x-1 group-hover:text-teal-600" />
          </h3>
          <p className="mt-1.5 text-sm leading-relaxed text-slate-600">
            Monitor total screenings, mean uncalibrated model score, DR stage
            distributions, and recent results.
          </p>
        </Link>

        <Link to="/history" className="medical-card-hover group p-6">
          <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-sky-50 text-sky-600">
            <History className="h-5 w-5" />
          </div>
          <h3 className="mt-4 flex items-center justify-between text-base font-semibold text-slate-900">
            Prediction History
            <ArrowRight className="h-4 w-4 text-slate-400 transition-transform group-hover:translate-x-1 group-hover:text-sky-600" />
          </h3>
          <p className="mt-1.5 text-sm leading-relaxed text-slate-600">
            Search, filter, and revisit saved Diabetic Retinopathy screening
            records and uploaded retinal photographs.
          </p>
        </Link>
      </section>

      <DisclaimerBox />
    </div>
  );
}
