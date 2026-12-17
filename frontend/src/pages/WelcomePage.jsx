import React from 'react';
import { Sprout, Sparkles, CheckCircle2, Server, Database, Shield } from 'lucide-react';
import { useApp } from '../context/AppContext';

export default function WelcomePage() {
  const { backendStatus, refreshHealth } = useApp();

  return (
    <div className="max-w-4xl mx-auto py-12 px-4 sm:px-6">
      {/* Hero Welcome Banner */}
      <div className="bg-white rounded-2xl shadow-sm border border-stone-200 overflow-hidden mb-8">
        <div className="bg-gradient-to-r from-botanical-900 to-botanical-800 p-8 sm:p-10 text-white">
          <div className="inline-flex items-center space-x-2 px-3 py-1 rounded-full bg-white/10 text-sage-500 text-xs font-medium mb-4 backdrop-blur-sm">
            <Sparkles className="w-3.5 h-3.5" />
            <span>FloraCure v2.1 Platform</span>
          </div>
          <h1 className="text-3xl sm:text-4xl font-extrabold tracking-tight text-white mb-3">
            FloraCure — AI-Powered Botanical Intelligence
          </h1>
          <p className="text-stone-200 text-sm sm:text-base max-w-2xl leading-relaxed">
            A modern, responsive platform integrating deep learning computer vision, verified ethnobotanical taxonomy, and agentic AI for medicinal plant identification and guidance.
          </p>
        </div>

        {/* Phase 1 Verification Status Block */}
        <div className="p-6 sm:p-8 bg-stone-50 border-t border-stone-200">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-base font-semibold text-stone-800 flex items-center space-x-2">
              <Server className="w-4 h-4 text-botanical-700" />
              <span>Full-Stack Foundation Status (Phase 1)</span>
            </h2>
            <button
              onClick={refreshHealth}
              className="text-xs px-3 py-1 rounded-md bg-white border border-stone-300 text-stone-700 hover:bg-stone-50 transition-colors font-medium shadow-sm"
            >
              Re-check Connectivity
            </button>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {/* React Frontend Tile */}
            <div className="bg-white p-4 rounded-xl border border-stone-200 shadow-sm flex items-start space-x-3">
              <div className="p-2 rounded-lg bg-emerald-50 text-emerald-700">
                <CheckCircle2 className="w-5 h-5" />
              </div>
              <div>
                <p className="text-xs font-semibold text-stone-900">React + Vite</p>
                <p className="text-xs text-stone-500">v18.3.1 / Tailwind 3.4</p>
                <span className="inline-block mt-2 text-[10px] uppercase font-bold text-emerald-600 bg-emerald-50 px-2 py-0.5 rounded">
                  Active
                </span>
              </div>
            </div>

            {/* FastAPI Gateway Tile */}
            <div className="bg-white p-4 rounded-xl border border-stone-200 shadow-sm flex items-start space-x-3">
              <div className={`p-2 rounded-lg ${backendStatus.connected ? 'bg-emerald-50 text-emerald-700' : 'bg-rose-50 text-rose-700'}`}>
                <Server className="w-5 h-5" />
              </div>
              <div>
                <p className="text-xs font-semibold text-stone-900">FastAPI Gateway</p>
                <p className="text-xs text-stone-500">
                  {backendStatus.loading ? 'Checking...' : backendStatus.connected ? 'v0.115.6 (/api/v1)' : 'Unreachable'}
                </p>
                <span className={`inline-block mt-2 text-[10px] uppercase font-bold px-2 py-0.5 rounded ${
                  backendStatus.connected ? 'text-emerald-600 bg-emerald-50' : 'text-rose-600 bg-rose-50'
                }`}>
                  {backendStatus.connected ? 'Connected' : 'Offline'}
                </span>
              </div>
            </div>

            {/* Database Engine Tile */}
            <div className="bg-white p-4 rounded-xl border border-stone-200 shadow-sm flex items-start space-x-3">
              <div className={`p-2 rounded-lg ${backendStatus.data?.database?.connected ? 'bg-emerald-50 text-emerald-700' : 'bg-stone-100 text-stone-600'}`}>
                <Database className="w-5 h-5" />
              </div>
              <div>
                <p className="text-xs font-semibold text-stone-900">Database Layer</p>
                <p className="text-xs text-stone-500">
                  {backendStatus.data?.database?.dialect || 'SQLAlchemy 2.0'}
                </p>
                <span className={`inline-block mt-2 text-[10px] uppercase font-bold px-2 py-0.5 rounded ${
                  backendStatus.data?.database?.connected ? 'text-emerald-600 bg-emerald-50' : 'text-stone-600 bg-stone-100'
                }`}>
                  {backendStatus.data?.database?.connected ? 'Ping Verified' : 'Standby'}
                </span>
              </div>
            </div>
          </div>

          {/* Backend Response Payload Debug (Clean) */}
          {backendStatus.data && (
            <div className="mt-4 p-3 rounded-lg bg-stone-100 border border-stone-200 text-xs font-mono text-stone-600">
              <p className="font-semibold text-stone-700 mb-1">Health Response Payload:</p>
              <pre className="overflow-x-auto">{JSON.stringify(backendStatus.data, null, 2)}</pre>
            </div>
          )}
        </div>
      </div>

      {/* Notice on Phase 1 Scope */}
      <div className="p-4 rounded-xl bg-blue-50/70 border border-blue-200 text-blue-900 text-xs flex items-start space-x-3">
        <Shield className="w-4 h-4 text-blue-700 mt-0.5 flex-shrink-0" />
        <div>
          <span className="font-semibold">Phase 1 Boundary Notice:</span> This view represents the foundational application shell. High-fidelity botanical design tokens, dashboard navigation, and authentication views are scheduled for Phase 2 and Phase 3.
        </div>
      </div>
    </div>
  );
}
