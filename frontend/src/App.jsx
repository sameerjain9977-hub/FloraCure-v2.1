import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AppProvider } from './context/AppContext';
import { AuthProvider } from './context/AuthContext';
import AppLayout from './layouts/AppLayout';

import DashboardPage from './pages/DashboardPage';
import IdentifyPage from './pages/IdentifyPage';
import HerbLibraryPage from './pages/HerbLibraryPage';
import DiseaseGuidancePage from './pages/DiseaseGuidancePage';
import AssistantPage from './pages/AssistantPage';
import HistoryPage from './pages/HistoryPage';
import GardenPage from './pages/GardenPage';
import SettingsPage from './pages/SettingsPage';
import ProfilePage from './pages/ProfilePage';
import AdminPage from './pages/AdminPage';
import BotanicalInfoPage from './pages/BotanicalInfoPage';

import LoginPage from './pages/auth/LoginPage';
import RegisterPage from './pages/auth/RegisterPage';
import ForgotPasswordPage from './pages/auth/ForgotPasswordPage';
import ResetPasswordPage from './pages/auth/ResetPasswordPage';

import { ProtectedRoute, GuestRoute, AdminRoute } from './components/auth/RouteGuards';

export default function App() {
  return (
    <AppProvider>
      <AuthProvider>
        <BrowserRouter>
          <Routes>
            {/* Guest Authentication Routes */}
            <Route
              path="/login"
              element={
                <GuestRoute>
                  <LoginPage />
                </GuestRoute>
              }
            />
            <Route
              path="/register"
              element={
                <GuestRoute>
                  <RegisterPage />
                </GuestRoute>
              }
            />
            <Route
              path="/forgot-password"
              element={
                <GuestRoute>
                  <ForgotPasswordPage />
                </GuestRoute>
              }
            />
            <Route
              path="/reset-password"
              element={
                <GuestRoute>
                  <ResetPasswordPage />
                </GuestRoute>
              }
            />

            {/* Application Shell Routes */}
            <Route path="/" element={<AppLayout />}>
              <Route index element={<DashboardPage />} />
              <Route path="identify" element={<IdentifyPage />} />
              <Route path="herbs" element={<HerbLibraryPage />} />
              <Route path="disease-guidance" element={<DiseaseGuidancePage />} />
              <Route
                path="assistant"
                element={
                  <ProtectedRoute>
                    <AssistantPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="history"
                element={
                  <ProtectedRoute>
                    <HistoryPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="garden"
                element={
                  <ProtectedRoute>
                    <GardenPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="profile"
                element={
                  <ProtectedRoute>
                    <ProfilePage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="admin"
                element={
                  <AdminRoute>
                    <AdminPage />
                  </AdminRoute>
                }
              />
              <Route path="settings" element={<SettingsPage />} />

              {/* Footer & Informational Routes */}
              <Route path="about" element={<BotanicalInfoPage topicKey="about" />} />
              <Route path="mission" element={<BotanicalInfoPage topicKey="mission" />} />
              <Route path="plant-care" element={<BotanicalInfoPage topicKey="plant-care" />} />
              <Route path="contact" element={<BotanicalInfoPage topicKey="contact" />} />
              <Route path="help" element={<BotanicalInfoPage topicKey="help" />} />
              <Route path="faqs" element={<BotanicalInfoPage topicKey="faqs" />} />
              <Route path="privacy" element={<BotanicalInfoPage topicKey="privacy" />} />
              <Route path="terms" element={<BotanicalInfoPage topicKey="terms" />} />
              <Route path="disclaimer" element={<BotanicalInfoPage topicKey="disclaimer" />} />

              <Route path="*" element={<Navigate to="/" replace />} />
            </Route>
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </AppProvider>
  );
}
