import { Navigate, Route, Routes } from "react-router-dom";
import { Layout } from "./components/Layout";
import { ApprovalsPage } from "./pages/ApprovalsPage";
import { AuditPage } from "./pages/AuditPage";
import { BuilderPage } from "./pages/BuilderPage";
import { ChatPage } from "./pages/ChatPage";
import { DashboardPage } from "./pages/DashboardPage";
import { GitHubPage } from "./pages/GitHubPage";
import { LinuxPage } from "./pages/LinuxPage";
import { PiPage } from "./pages/PiPage";
import { VoicePage } from "./pages/VoicePage";

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<DashboardPage />} />
        <Route path="chat" element={<ChatPage />} />
        <Route path="voice" element={<VoicePage />} />
        <Route path="linux" element={<LinuxPage />} />
        <Route path="pi" element={<PiPage />} />
        <Route path="github" element={<GitHubPage />} />
        <Route path="builder" element={<BuilderPage />} />
        <Route path="approvals" element={<ApprovalsPage />} />
        <Route path="audit" element={<AuditPage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  );
}
