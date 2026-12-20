import { lazy, Suspense, type ReactNode } from "react";
import { Navigate, Route, Routes, useLocation } from "react-router-dom";
import Layout from "./components/Layout";
import { useAuth } from "./hooks/useAuth";
import Landing from "./pages/Landing";
import AuthPage from "./pages/Auth";

const Dashboard = lazy(() => import("./pages/Dashboard"));
const JobExplorer = lazy(() => import("./pages/JobExplorer"));
const SkillsDirectory = lazy(() => import("./pages/SkillsDirectory"));
const SkillDetail = lazy(() => import("./pages/SkillDetail"));
const Emerging = lazy(() => import("./pages/Emerging"));
const NetworkPage = lazy(() => import("./pages/NetworkPage"));
const Forecast = lazy(() => import("./pages/Forecast"));
const Careers = lazy(() => import("./pages/Careers"));
const GapAnalyzer = lazy(() => import("./pages/GapAnalyzer"));
const Assistant = lazy(() => import("./pages/Assistant"));
const Reports = lazy(() => import("./pages/Reports"));
const Settings = lazy(() => import("./pages/Settings"));

function RequireAuth({ children }: { children: ReactNode }) {
  const { user, ready } = useAuth();
  const loc = useLocation();
  if (!ready) return <div className="grid min-h-screen place-items-center"><div className="skeleton h-8 w-8 rounded-full" /></div>;
  if (!user) return <Navigate to="/login" replace state={{ from: loc.pathname }} />;
  return <>{children}</>;
}

function PageFallback() {
  return (
    <div className="space-y-4">
      <div className="skeleton h-8 w-72" />
      <div className="skeleton h-4 w-96" />
      <div className="grid grid-cols-1 gap-4 pt-4 md:grid-cols-3">
        {[0, 1, 2].map((i) => <div key={i} className="skeleton h-40" />)}
      </div>
    </div>
  );
}

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Landing />} />
      <Route path="/login" element={<AuthPage mode="login" />} />
      <Route path="/register" element={<AuthPage mode="register" />} />
      <Route path="/app" element={<RequireAuth><Layout /></RequireAuth>}>
        <Route index element={<Suspense fallback={<PageFallback />}><Dashboard /></Suspense>} />
        <Route path="jobs" element={<Suspense fallback={<PageFallback />}><JobExplorer /></Suspense>} />
        <Route path="skills" element={<Suspense fallback={<PageFallback />}><SkillsDirectory /></Suspense>} />
        <Route path="skills/:slug" element={<Suspense fallback={<PageFallback />}><SkillDetail /></Suspense>} />
        <Route path="emerging" element={<Suspense fallback={<PageFallback />}><Emerging /></Suspense>} />
        <Route path="network" element={<Suspense fallback={<PageFallback />}><NetworkPage /></Suspense>} />
        <Route path="forecast" element={<Suspense fallback={<PageFallback />}><Forecast /></Suspense>} />
        <Route path="careers" element={<Suspense fallback={<PageFallback />}><Careers /></Suspense>} />
        <Route path="gap" element={<Suspense fallback={<PageFallback />}><GapAnalyzer /></Suspense>} />
        <Route path="assistant" element={<Suspense fallback={<PageFallback />}><Assistant /></Suspense>} />
        <Route path="reports" element={<Suspense fallback={<PageFallback />}><Reports /></Suspense>} />
        <Route path="settings" element={<Suspense fallback={<PageFallback />}><Settings /></Suspense>} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
