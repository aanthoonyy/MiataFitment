import { Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider } from "./provider/AuthProvider";

import VisualizerPage from "@/pages/VisualizerPage";
import LoginPage from "@/components/LoginPage";
import ResetPasswordPage from "@/pages/ResetPasswordPage";

const App = () => {
  return (
    <AuthProvider>
      <Routes>
        <Route path="/" element={<VisualizerPage />} />
        {/* Old share links point here; keep their query string. */}
        <Route path="visualizer" element={<VisualizerPage />} />
        <Route path="login" element={<LoginPage />} />
        <Route path="reset-password" element={<ResetPasswordPage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </AuthProvider>
  );
};

export default App;
