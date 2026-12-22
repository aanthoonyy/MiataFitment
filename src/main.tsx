import { lazy, Suspense } from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider } from "./provider/AuthProvider";

import VisualizerPage from "@/pages/VisualizerPage";

// Most visits never sign in, so these arrive only when opened.
const LoginPage = lazy(async () => ({ default: (await import("@/components/LoginPage")).LoginPage }));
const ResetPasswordPage = lazy(async () => ({
  default: (await import("@/pages/ResetPasswordPage")).ResetPasswordPage,
}));

const App = () => {
  return (
    <AuthProvider>
      <Suspense fallback={<div className="aero-sky fixed inset-0" />}>
        <Routes>
          <Route path="/" element={<VisualizerPage />} />
          {/* Old share links point here; keep their query string. */}
          <Route path="visualizer" element={<VisualizerPage />} />
          <Route path="login" element={<LoginPage />} />
          <Route path="reset-password" element={<ResetPasswordPage />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </Suspense>
    </AuthProvider>
  );
};

export default App;
