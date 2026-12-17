import React, { useEffect } from 'react';
import { NavLink, useLocation } from 'react-router-dom';
import { X, Sprout, User, ShieldCheck } from 'lucide-react';
import { NAVIGATION_ITEMS } from './Sidebar';
import { useApp } from '../../context/AppContext';
import { useAuth } from '../../context/AuthContext';

export function MobileDrawer({ isOpen, onClose }) {
  const location = useLocation();
  const { backendStatus } = useApp();
  const { isAuthenticated, isAdmin } = useAuth();

  const navItems = [
    ...NAVIGATION_ITEMS,
    ...(isAuthenticated ? [{ path: '/profile', label: 'My Profile', icon: User }] : []),
    ...(isAdmin ? [{ path: '/admin', label: 'Administration', icon: ShieldCheck }] : []),
  ];

  // Close drawer on route change
  useEffect(() => {
    if (isOpen) {
      onClose();
    }
  }, [location.pathname]);

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 md:hidden">
      {/* Backdrop */}
      <div
        className="fixed inset-0 bg-[#0D2B1E]/50 backdrop-blur-sm transition-opacity"
        onClick={onClose}
        aria-hidden="true"
      />

      {/* Slide-over Green Glass Drawer Panel */}
      <div className="fixed inset-y-0 left-0 w-72 glass-surface-strong shadow-2xl flex flex-col z-10 border-r border-white/65 dark:border-botanical-800">
        {/* Drawer Header */}
        <div className="h-16 px-4 flex items-center justify-between border-b border-[#174C35]/10 dark:border-botanical-800/60">
          <div className="flex items-center space-x-3">
            <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-[#174C35] to-[#27834A] flex items-center justify-center text-white shadow-sm">
              <Sprout className="w-5 h-5 text-[#A8CDB4]" />
            </div>
            <div>
              <span className="text-base font-extrabold text-[#174C35] dark:text-white">FloraCure</span>
              <span className="text-[10px] ml-1.5 px-2 py-0.5 rounded-full bg-[#EDF5EF] dark:bg-botanical-900 text-[#27834A] dark:text-[#A8CDB4] font-bold">
                v2.1
              </span>
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-1.5 rounded-xl text-[#718477] hover:text-[#174C35] dark:hover:text-white hover:bg-[#EDF5EF] dark:hover:bg-botanical-900"
            aria-label="Close navigation"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Navigation Items */}
        <div className="flex-1 py-4 px-3 space-y-1 overflow-y-auto botanical-scroll">
          {navItems.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.path}
                to={item.path}
                end={item.path === '/'}
                className={({ isActive }) =>
                  `flex items-center space-x-3 px-3.5 py-2.5 rounded-xl font-semibold text-sm transition-all ${
                    isActive
                      ? 'bg-gradient-to-r from-[#174C35] to-[#27834A] text-white shadow-botanical'
                      : 'text-[#193529]/85 dark:text-sage-200 hover:bg-[#EDF5EF]/90 dark:hover:bg-botanical-900/60 hover:text-[#174C35]'
                  }`
                }
              >
                {({ isActive }) => (
                  <>
                    <Icon className={`w-5 h-5 ${isActive ? 'text-[#A8CDB4]' : 'text-[#718477] dark:text-sage-400'}`} />
                    <span className="flex-1">{item.label}</span>
                    {item.highlight && (
                      <span className={`w-2 h-2 rounded-full ${isActive ? 'bg-[#A8CDB4]' : 'bg-[#329B68]'}`} />
                    )}
                  </>
                )}
              </NavLink>
            );
          })}
        </div>

        {/* Footer info */}
        <div className="p-4 border-t border-[#174C35]/10 dark:border-botanical-800/60 bg-[#EDF5EF]/60 dark:bg-botanical-950/60 text-xs text-[#718477] dark:text-sage-400">
          <div className="flex items-center justify-between mb-1">
            <span>FastAPI Gateway:</span>
            <span className={backendStatus.connected ? 'text-[#27834A] dark:text-emerald-300 font-bold' : 'text-rose-600 font-bold'}>
              {backendStatus.connected ? 'Online (8001)' : 'Offline'}
            </span>
          </div>
          <p className="text-[11px] opacity-80">FloraCure &copy; 2026 Botanical AI</p>
        </div>
      </div>
    </div>
  );
}
