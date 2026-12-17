import React from 'react';
import { Outlet, Link } from 'react-router-dom';
import { Sprout, Activity, ShieldCheck } from 'lucide-react';
import { useApp } from '../context/AppContext';

export default function RootLayout() {
  const { backendStatus } = useApp();

  return (
    <div className="flex flex-col min-h-screen">
      {/* Top Header Shell */}
      <header className="bg-white border-b border-stone-200 sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          <div className="flex items-center space-x-3">
            <div className="w-10 h-10 rounded-xl bg-botanical-900 flex items-center justify-center text-white shadow-sm">
              <Sprout className="w-6 h-6 text-sage-500" />
            </div>
            <div>
              <span className="text-xl font-bold tracking-tight text-botanical-900">FloraCure</span>
              <span className="text-xs ml-2 px-2 py-0.5 rounded-full bg-stone-100 text-stone-600 font-medium">v2.1</span>
            </div>
          </div>

          <div className="flex items-center space-x-4">
            <div className="flex items-center space-x-2 text-xs">
              <span className="text-stone-500 font-medium">API Gateway:</span>
              {backendStatus.loading ? (
                <span className="inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium bg-amber-100 text-amber-800 animate-pulse">
                  Connecting...
                </span>
              ) : backendStatus.connected ? (
                <span className="inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium bg-emerald-100 text-emerald-800">
                  <span className="w-1.5 h-1.5 mr-1.5 rounded-full bg-emerald-600"></span>
                  Online
                </span>
              ) : (
                <span className="inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium bg-rose-100 text-rose-800">
                  <span className="w-1.5 h-1.5 mr-1.5 rounded-full bg-rose-600"></span>
                  Offline
                </span>
              )}
            </div>
          </div>
        </div>
      </header>

      {/* Main Content Viewport */}
      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <Outlet />
      </main>

      {/* Minimal Footer Shell */}
      <footer className="bg-white border-t border-stone-200 py-4 text-center text-xs text-stone-500">
        FloraCure Botanical Intelligence Platform &copy; 2026. Phase 1 Base Application Shell.
      </footer>
    </div>
  );
}
