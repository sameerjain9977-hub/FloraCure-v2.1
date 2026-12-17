import React, { createContext, useContext, useState, useEffect } from 'react';
import { checkHealth } from '../services/api';

const AppContext = createContext(null);

const DEFAULT_SETTINGS = {
  theme: 'light', // 'light', 'dark', 'system'
  compactMode: false,
  reducedMotion: false,
  highContrast: false,
  sidebarCollapsed: false,
  notificationsEnabled: true,
};

export const AppProvider = ({ children }) => {
  // 1. Backend Connectivity State
  const [backendStatus, setBackendStatus] = useState({
    loading: true,
    connected: false,
    data: null,
    error: null,
  });

  // 2. Real Local User Preferences State (persisted in localStorage)
  const [settings, setSettings] = useState(() => {
    try {
      const saved = localStorage.getItem('floracure_preferences');
      return saved ? { ...DEFAULT_SETTINGS, ...JSON.parse(saved) } : DEFAULT_SETTINGS;
    } catch {
      return DEFAULT_SETTINGS;
    }
  });

  // Persist settings changes
  useEffect(() => {
    try {
      localStorage.setItem('floracure_preferences', JSON.stringify(settings));
    } catch (e) {
      console.warn('Failed to save preferences to localStorage', e);
    }
  }, [settings]);

  // Apply visual preference classes to document root
  useEffect(() => {
    const root = document.documentElement;
    if (settings.highContrast) {
      root.classList.add('high-contrast');
    } else {
      root.classList.remove('high-contrast');
    }

    if (settings.reducedMotion) {
      root.classList.add('reduced-motion');
    } else {
      root.classList.remove('reduced-motion');
    }

    // Apply dark theme class
    const isDark =
      settings.theme === 'dark' ||
      (settings.theme === 'system' && window.matchMedia('(prefers-color-scheme: dark)').matches);

    if (isDark) {
      root.classList.add('dark');
    } else {
      root.classList.remove('dark');
    }
  }, [settings.theme, settings.highContrast, settings.reducedMotion]);

  const updateSettings = (key, value) => {
    setSettings((prev) => ({
      ...prev,
      [key]: value,
    }));
  };

  const resetSettings = () => {
    setSettings(DEFAULT_SETTINGS);
  };

  // Health Polling
  const fetchHealth = async () => {
    setBackendStatus((prev) => ({ ...prev, loading: true }));
    try {
      const data = await checkHealth();
      setBackendStatus({
        loading: false,
        connected: data.status === 'ok',
        data,
        error: null,
      });
    } catch (err) {
      setBackendStatus({
        loading: false,
        connected: false,
        data: null,
        error: err.message || 'Unable to reach backend API',
      });
    }
  };

  useEffect(() => {
    fetchHealth();
  }, []);

  return (
    <AppContext.Provider
      value={{
        backendStatus,
        refreshHealth: fetchHealth,
        settings,
        updateSettings,
        resetSettings,
      }}
    >
      {children}
    </AppContext.Provider>
  );
};

export const useApp = () => {
  const context = useContext(AppContext);
  if (!context) {
    throw new Error('useApp must be used within an AppProvider');
  }
  return context;
};
