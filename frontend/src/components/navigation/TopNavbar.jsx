import React, { useState } from 'react';
import { Menu, Camera, LogIn, LogOut, Shield, Sun, Moon, Search, Sprout } from 'lucide-react';
import { useNavigate, useLocation, Link } from 'react-router-dom';
import { useApp } from '../../context/AppContext';
import { useAuth } from '../../context/AuthContext';
import { Button } from '../ui/Button';
import { ConfirmationDialog } from '../ui/Modal';
import { NAVIGATION_ITEMS } from './Sidebar';

const EXTRA_ROUTE_LABELS = [
  { path: '/profile', label: 'My Profile' },
  { path: '/admin', label: 'Administration' },
  { path: '/about', label: 'About FloraCure' },
  { path: '/mission', label: 'Our Mission' },
  { path: '/plant-care', label: 'Plant Care Guidance' },
  { path: '/contact', label: 'Contact & Feedback' },
  { path: '/help', label: 'Help & Support' },
  { path: '/faqs', label: 'FAQs' },
  { path: '/privacy', label: 'Privacy Policy' },
  { path: '/terms', label: 'Terms of Service' },
  { path: '/disclaimer', label: 'Disclaimer' },
];

export function TopNavbar({ onOpenMobileMenu }) {
  const navigate = useNavigate();
  const location = useLocation();
  const { backendStatus, settings, updateSettings } = useApp();
  const { user, isAuthenticated, isAdmin, logout } = useAuth();
  const [showLogoutConfirm, setShowLogoutConfirm] = useState(false);

  const currentNav =
    [...NAVIGATION_ITEMS, ...EXTRA_ROUTE_LABELS].find((item) =>
      item.path === '/' ? location.pathname === '/' : location.pathname.startsWith(item.path)
    ) || { label: 'FloraCure' };

  const isDarkActive =
    settings.theme === 'dark' ||
    (settings.theme === 'system' &&
      typeof window !== 'undefined' &&
      window.matchMedia('(prefers-color-scheme: dark)').matches);

  const toggleTheme = () => {
    updateSettings('theme', isDarkActive ? 'light' : 'dark');
  };

  return (
    <div className="sticky top-3 z-20 px-4 sm:px-6 lg:px-8 pt-3">
      <header className="h-14 sm:h-16 glass-surface-strong rounded-2xl max-w-7xl mx-auto flex items-center justify-between px-3.5 sm:px-5">
        {/* Left: Mobile menu button + brand/breadcrumbs */}
        <div className="flex items-center space-x-3 min-w-0">
          <button
            onClick={onOpenMobileMenu}
            className="md:hidden p-2 rounded-xl text-[#174C35] dark:text-botanical-100 bg-[#EDF5EF]/80 dark:bg-botanical-900/70 hover:bg-[#DCECE0] transition-colors"
            aria-label="Open navigation menu"
          >
            <Menu className="w-5 h-5" />
          </button>

          <Link to="/" className="md:hidden flex items-center space-x-2">
            <div className="w-7 h-7 rounded-lg bg-gradient-to-br from-[#174C35] to-[#27834A] flex items-center justify-center text-white">
              <Sprout className="w-4 h-4 text-[#A8CDB4]" />
            </div>
          </Link>

          <div className="flex items-center space-x-2 min-w-0">
            <span className="text-xs font-semibold text-[#718477] dark:text-sage-400 hidden lg:inline">
              FloraCure
            </span>
            <span className="text-xs text-[#A8CDB4] hidden lg:inline">/</span>
            <span className="text-sm sm:text-base lg:text-lg font-extrabold text-[#174C35] dark:text-white truncate tracking-tight">
              {currentNav.label}
            </span>
          </div>
        </div>

        {/* Right: Quick Search Pill, Identify CTA, Theme Toggle, Status, Profile */}
        <div className="flex items-center space-x-2 sm:space-x-2.5 flex-shrink-0">
          {location.pathname !== '/herbs' && (
            <button
              onClick={() => navigate('/herbs')}
              className="hidden xl:inline-flex items-center space-x-2 px-3.5 py-1.5 rounded-full bg-white/80 dark:bg-botanical-900/70 border border-[#A8CDB4]/55 dark:border-botanical-700/60 text-xs font-medium text-[#718477] dark:text-sage-300 hover:text-[#174C35] dark:hover:text-white hover:border-[#329B68] transition-all whitespace-nowrap"
              title="Search 60 Botanical Species"
            >
              <Search className="w-3.5 h-3.5 text-[#27834A]" />
              <span>Search 60 Herbs...</span>
            </button>
          )}

          {location.pathname !== '/identify' && (
            <Button
              size="sm"
              icon={Camera}
              onClick={() => navigate('/identify')}
              className="hidden lg:inline-flex whitespace-nowrap rounded-full"
            >
              Identify Plant
            </Button>
          )}

          {/* Quick Light/Dark Toggle */}
          <button
            onClick={toggleTheme}
            className="p-2 rounded-full text-[#718477] dark:text-sage-300 hover:text-[#174C35] dark:hover:text-white bg-white/70 dark:bg-botanical-900/60 border border-[#A8CDB4]/45 dark:border-botanical-700/50 transition-colors"
            title={isDarkActive ? 'Switch to Green Glass Light' : 'Switch to Botanical Dark'}
            aria-label="Toggle visual theme"
          >
            {isDarkActive ? <Sun className="w-4 h-4 text-amber-300" /> : <Moon className="w-4 h-4" />}
          </button>

          {/* API Gateway Pill */}
          <div className="hidden xl:flex items-center space-x-2 px-3 py-1.5 rounded-full bg-[#EDF5EF]/90 dark:bg-botanical-900/75 border border-[#A8CDB4]/60 dark:border-botanical-700/60 text-xs font-semibold text-[#193529] dark:text-sage-200">
            <span
              className={`w-2 h-2 rounded-full ${
                backendStatus.connected ? 'bg-[#329B68]' : 'bg-rose-500'
              }`}
            />
            <span className={backendStatus.connected ? 'text-[#27834A] dark:text-emerald-300' : 'text-rose-600'}>
              {backendStatus.loading ? '...' : backendStatus.connected ? 'Gateway Active' : 'Offline'}
            </span>
          </div>

          {/* User Account / Profile Menu */}
          {isAuthenticated ? (
            <div className="flex items-center space-x-2 pl-2 border-l border-[#174C35]/10 dark:border-botanical-800/70">
              {isAdmin && (
                <Link to="/admin">
                  <Button size="sm" variant="outline" icon={Shield} className="hidden sm:inline-flex text-xs py-1.5 px-2.5 rounded-full">
                    Admin
                  </Button>
                </Link>
              )}

              <Link
                to="/profile"
                className="flex items-center space-x-2.5 hover:opacity-85 transition-opacity p-0.5 rounded-full"
                title="View Account Profile"
              >
                <div className="w-8 h-8 rounded-full bg-gradient-to-br from-[#174C35] to-[#27834A] text-white font-bold text-xs flex items-center justify-center shadow-sm ring-2 ring-white/80 dark:ring-botanical-800">
                  {user.full_name?.charAt(0).toUpperCase() || 'U'}
                </div>
                <div className="hidden xl:flex flex-col text-left pr-1">
                  <span className="text-xs font-bold text-[#193529] dark:text-white truncate max-w-[110px] leading-tight">
                    {user.full_name}
                  </span>
                  <span className="text-[10px] text-[#718477] dark:text-sage-400 capitalize">
                    {user.role}
                  </span>
                </div>
              </Link>

              <button
                onClick={() => setShowLogoutConfirm(true)}
                className="p-2 rounded-full text-[#718477] hover:text-rose-600 hover:bg-rose-50/90 dark:hover:bg-rose-950/50 transition-colors"
                title="Sign Out"
                aria-label="Sign Out"
              >
                <LogOut className="w-4 h-4" />
              </button>
            </div>
          ) : (
            <div className="flex items-center space-x-2 pl-2 border-l border-[#174C35]/10 dark:border-botanical-800/70">
              <Link to="/login">
                <Button size="sm" variant="outline" icon={LogIn} className="rounded-full">
                  Sign In
                </Button>
              </Link>
            </div>
          )}
        </div>
      </header>

      <ConfirmationDialog
        isOpen={showLogoutConfirm}
        onClose={() => setShowLogoutConfirm(false)}
        onConfirm={logout}
        title="Sign Out of FloraCure?"
        message="You will need to sign in again to access your authenticated plant scan history and botanical sessions."
        confirmText="Sign Out"
      />
    </div>
  );
}
