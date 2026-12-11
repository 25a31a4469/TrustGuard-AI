import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AppProvider } from './context/AppContext';
import { AppShell } from './components/AppShell';
import { LandingPage } from './pages/LandingPage';
import { LoginPage } from './pages/LoginPage';
import { RegisterPage } from './pages/RegisterPage';
import { DashboardPage } from './pages/DashboardPage';
import { MultimodalScannerPage } from './pages/MultimodalScannerPage';
import { FakeNewsPage } from './pages/FakeNewsPage';
import { DeepfakeAudioPage } from './pages/DeepfakeAudioPage';
import { PhishingPage } from './pages/PhishingPage';
import { ScamChatPage } from './pages/ScamChatPage';
import { DocumentVerifierPage } from './pages/DocumentVerifierPage';
import { RegionalAiPage } from './pages/RegionalAiPage';
import { EvidenceCenterPage } from './pages/EvidenceCenterPage';
import { FamilySafetyPage } from './pages/FamilySafetyPage';
import { ThreatMapPage } from './pages/ThreatMapPage';
import { HistoryPage } from './pages/HistoryPage';
import { SettingsPage } from './pages/SettingsPage';
import { DeepfakeImagePage } from './pages/DeepfakeImagePage';
import { DeepfakeVideoPage } from './pages/DeepfakeVideoPage';
import { QrUpiScannerPage } from './pages/QrUpiScannerPage';
import { FactCheckerPage } from './pages/FactCheckerPage';
import { StudentShieldPage } from './pages/StudentShieldPage';
import { BrandGuardPage } from './pages/BrandGuardPage';
import { ScamAssistantPage } from './pages/ScamAssistantPage';
import { CommunityReportsPage } from './pages/CommunityReportsPage';
import { ModelEvaluationPage } from './pages/ModelEvaluationPage';
import { SystemHealthPage } from './pages/SystemHealthPage';

export function App() {
  return (
    <AppProvider>
      <BrowserRouter basename={import.meta.env.BASE_URL}>
        <Routes>
          {/* Standalone SaaS Public & Auth Pages */}
          <Route path="/" element={<LandingPage />} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
          <Route path="/auth" element={<Navigate to="/login" replace />} />

          {/* Application Command Center Pages */}
          <Route element={<AppShell />}>
            <Route path="/dashboard" element={<DashboardPage />} />
            <Route path="/scanner" element={<MultimodalScannerPage />} />
            <Route path="/fake-news" element={<FakeNewsPage />} />
            <Route path="/fact-checker" element={<FactCheckerPage />} />
            <Route path="/deepfake-audio" element={<DeepfakeAudioPage />} />
            <Route path="/deepfake-image" element={<DeepfakeImagePage />} />
            <Route path="/deepfake-video" element={<DeepfakeVideoPage />} />
            <Route path="/phishing" element={<PhishingPage />} />
            <Route path="/qr-upi" element={<QrUpiScannerPage />} />
            <Route path="/scam-chat" element={<ScamChatPage />} />
            <Route path="/document-verifier" element={<DocumentVerifierPage />} />
            <Route path="/brand-guard" element={<BrandGuardPage />} />
            <Route path="/student-shield" element={<StudentShieldPage />} />
            <Route path="/assistant" element={<ScamAssistantPage />} />
            <Route path="/regional-ai" element={<RegionalAiPage />} />
            <Route path="/evidence" element={<EvidenceCenterPage />} />
            <Route path="/family-safety" element={<FamilySafetyPage />} />
            <Route path="/community-reports" element={<CommunityReportsPage />} />
            <Route path="/threat-map" element={<ThreatMapPage />} />
            <Route path="/history" element={<HistoryPage />} />
            <Route path="/model-evaluation" element={<ModelEvaluationPage />} />
            <Route path="/system-health" element={<SystemHealthPage />} />
            <Route path="/settings" element={<SettingsPage />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </AppProvider>
  );
}

export default App;
