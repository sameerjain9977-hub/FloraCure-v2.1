import React from 'react';
import { NavLink } from 'react-router-dom';
import {
  LayoutDashboard,
  ScanLine,
  BookOpen,
  Stethoscope,
  Sparkles,
  History,
  Sprout,
  Settings,
  ChevronLeft,
  ChevronRight,
  ShieldCheck,
  User,
} from 'lucide-react';
import { useApp } from '../../context/AppContext';
import { useAuth } from '../../context/AuthContext';

export const NAVIGATION_ITEMS = [
  { path: '/', label: 'Dashboard', icon: LayoutDashboard, group: 'core' },
  { path: '/identify', label: 'Plant Identification', icon: ScanLine, highlight: true, group: 'core' },
  { path: '/herbs', label: 'Herb Library', icon: BookOpen, group: 'core' },
  { path: '/disease-guidance', label: 'Disease Guidance', icon: Stethoscope, group: 'care' },
  { path: '/assistant', label: 'AI Botanical Assistant', icon: Sparkles, group: 'care' },
  { path: '/garden', label: 'Personal Garden', icon: Sprout, group: 'care' },
  { path: '/history', label: 'Scan History', icon: History, group: 'care' },
  { path: '/settings', label: 'Settings', icon: Settings, group: 'system' },
];

export function Sidebar() {
  const { settings, updateSettings, backendStatus } = useApp();
  const { isAuthenticated, isAdmin } = useAuth();
  const isCollapsed = settings.sidebarCollapsed;

  const navItems = [
    ...NAVIGATION_ITEMS,
    ...(isAuthenticated ? [{ path: '/profile', label: 'My Profile', icon: User, group: 'system' }] : []),
    ...(isAdmin ? [{ path: '/admin', label: 'Administration', icon: ShieldCheck, group: 'system' }] : []),
  ];

  const toggleSidebar = () => {
    updateSettings('sidebarCollapsed', !isCollapsed);
  };

  return (
    <aside
      className={`hidden md:flex flex-col sticky top-3 h-[calc(100vh-24px)] ml-3 my-3 rounded-3xl glass-surface transition-all duration-300 ease-in-out z-30 select-none ${
        isCollapsed ? 'w-[80px]' : 'w-64'
      }`}
    >
      {/* Brand Header */}
      <div className="h-16 flex items-center justify-between px-4 border-b border-[#174C35]/10 dark:border-botanical-800/60 flex-shrink-0">
        <NavLink to="/" className="flex items-center space-x-3 overflow-hidden group">
          <div className="w-10 h-10 rounded-2xl bg-gradient-to-br from-[#174C35] to-[#27834A] flex items-center justify-center text-white shadow-botanical flex-shrink-0 group-hover:shadow-glow-emerald transition-shadow">
            <Sprout className="w-5 h-5 text-[#A8CDB4]" />
          </div>
          {!isCollapsed && (
            <div className="flex flex-col min-w-0">
              <span className="text-lg font-extrabold tracking-tight text-[#174C35] dark:text-white truncate leading-none">
                FloraCure
              </span>
              <span className="text-[10px] uppercase font-bold tracking-widest text-[#27834A] dark:text-[#A8CDB4] mt-1">
                Botanical AI
              </span>
            </div>
          )}
        </NavLink>

        <button
          onClick={toggleSidebar}
          className="p-1.5 rounded-xl text-[#718477] hover:text-[#174C35] dark:hover:text-white hover:bg-[#EDF5EF] dark:hover:bg-botanical-900/70 transition-colors"
          title={isCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          aria-label={isCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
        >
          {isCollapsed ? <ChevronRight className="w-4 h-4" /> : <ChevronLeft className="w-4 h-4" />}
        </button>
      </div>

      {/* Main Navigation Links */}
      <nav aria-label="Primary sidebar navigation" className="flex-1 py-4 px-3 overflow-y-auto botanical-scroll space-y-1.5">
        {navItems.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.path}
              to={item.path}
              end={item.path === '/'}
              title={isCollapsed ? item.label : undefined}
              className={({ isActive }) =>
                `flex items-center rounded-2xl transition-all duration-200 font-semibold text-sm group ${
                  isCollapsed ? 'justify-center px-2 py-3' : 'px-3.5 py-2.5 space-x-3'
                } ${
                  isActive
                    ? 'bg-gradient-to-r from-[#174C35] to-[#27834A] text-white shadow-botanical'
                    : 'text-[#193529]/80 dark:text-sage-200 hover:text-[#174C35] dark:hover:text-white hover:bg-[#EDF5EF]/85 dark:hover:bg-botanical-900/60'
                }`
              }
            >
              {({ isActive }) => (
                <>
                  <Icon
                    className={`flex-shrink-0 w-5 h-5 transition-colors ${
                      isActive
                        ? 'text-[#A8CDB4]'
                        : 'text-[#718477] dark:text-sage-400 group-hover:text-[#27834A] dark:group-hover:text-sage-200'
                    }`}
                  />
                  {!isCollapsed && <span className="truncate flex-1">{item.label}</span>}
                  {!isCollapsed && item.highlight && (
                    <span className={`w-2 h-2 rounded-full ${isActive ? 'bg-[#A8CDB4]' : 'bg-[#329B68]'}`} />
                  )}
                </>
              )}
            </NavLink>
          );
        })}
      </nav>

      {/* Footer Diagnostic Status Pill */}
      <div className="p-3 border-t border-[#174C35]/10 dark:border-botanical-800/60 flex-shrink-0">
        {!isCollapsed ? (
          <div className="flex items-center justify-between px-3 py-2 rounded-2xl bg-[#EDF5EF]/80 dark:bg-botanical-900/60 border border-[#A8CDB4]/50 dark:border-botanical-700/50 text-xs">
            <div className="flex items-center space-x-2 truncate">
              <span
                className={`w-2 h-2 rounded-full flex-shrink-0 ${
                  backendStatus.connected
                    ? 'bg-[#329B68] ring-3 ring-[#A8CDB4]/60'
                    : 'bg-rose-500 ring-3 ring-rose-200'
                }`}
              />
              <span className="text-[#193529] dark:text-botanical-100 truncate font-semibold">
                {backendStatus.loading
                  ? 'Connecting...'
                  : backendStatus.connected
                  ? 'API v2.1 Online'
                  : 'API Offline'}
              </span>
            </div>
            <span className="text-[10px] text-[#718477] dark:text-sage-400 font-mono font-semibold">8001</span>
          </div>
        ) : (
          <div className="flex justify-center" title={backendStatus.connected ? 'API Online' : 'API Offline'}>
            <span
              className={`w-2.5 h-2.5 rounded-full ${
                backendStatus.connected
                  ? 'bg-[#329B68] ring-4 ring-[#A8CDB4]/50'
                  : 'bg-rose-500 ring-4 ring-rose-200'
              }`}
            />
          </div>
        )}
      </div>
    </aside>
  );
}
