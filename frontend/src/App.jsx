import { lazy, Suspense, useCallback, useEffect, useState } from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { Loader2 } from "lucide-react";
import { fetchHealth } from "./api/client";
import Footer from "./components/Footer";
import Navbar from "./components/Navbar";

const LandingPage = lazy(() => import("./pages/LandingPage"));
const DashboardPage = lazy(() => import("./pages/DashboardPage"));
const AnalyzePage = lazy(() => import("./pages/AnalyzePage"));
const HistoryPage = lazy(() => import("./pages/HistoryPage"));
const HistoryDetailPage = lazy(() => import("./pages/HistoryDetailPage"));

function PageLoader() {
  return (
    <div className="flex min-h-[40vh] items-center justify-center gap-2 text-sm text-slate-500">
      <Loader2 className="h-5 w-5 animate-spin text-sky-600" />
      Loading page...
    </div>
  );
}

export default function App() {
  const [health, setHealth] = useState(null);
  const [healthError, setHealthError] = useState(null);

  const refreshHealth = useCallback(async () => {
    try {
      const data = await fetchHealth();
      setHealth(data);
      setHealthError(null);
    } catch (err) {
      setHealth(null);
      setHealthError(err.message || "Connection error");
    }
  }, []);

  useEffect(() => {
    refreshHealth();
  }, [refreshHealth]);

  return (
    <BrowserRouter>
      <div className="flex min-h-screen flex-col bg-slate-50">
        <Navbar health={health} healthError={healthError} />

        <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-8 sm:px-6 lg:px-8">
          <Suspense fallback={<PageLoader />}>
            <Routes>
              <Route
                path="/"
                element={
                  <LandingPage
                    health={health}
                    healthError={healthError}
                    onRefreshHealth={refreshHealth}
                  />
                }
              />
              <Route
                path="/dashboard"
                element={
                  <DashboardPage
                    health={health}
                    healthError={healthError}
                    onRefreshHealth={refreshHealth}
                  />
                }
              />
              <Route
                path="/analyze"
                element={
                  <AnalyzePage
                    health={health}
                    healthError={healthError}
                    onRefreshHealth={refreshHealth}
                  />
                }
              />
              <Route path="/history" element={<HistoryPage />} />
              <Route path="/history/:id" element={<HistoryDetailPage />} />
              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
          </Suspense>
        </main>

        <Footer />
      </div>
    </BrowserRouter>
  );
}
