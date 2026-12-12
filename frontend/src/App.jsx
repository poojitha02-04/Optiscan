import { useCallback, useEffect, useState } from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { fetchHealth } from "./api/client";
import Footer from "./components/Footer";
import Navbar from "./components/Navbar";
import AnalyzePage from "./pages/AnalyzePage";
import DashboardPage from "./pages/DashboardPage";
import HistoryDetailPage from "./pages/HistoryDetailPage";
import HistoryPage from "./pages/HistoryPage";
import LandingPage from "./pages/LandingPage";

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
        </main>

        <Footer />
      </div>
    </BrowserRouter>
  );
}
