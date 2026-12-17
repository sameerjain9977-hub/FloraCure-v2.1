import React, { useState } from 'react';
import { Outlet, NavLink } from 'react-router-dom';
import {
  LayoutDashboard,
  ScanLine,
  BookOpen,
  Sprout,
  Sparkles,
} from 'lucide-react';
import { Sidebar } from '../components/navigation/Sidebar';
import { TopNavbar } from '../components/navigation/TopNavbar';
import { MobileDrawer } from '../components/navigation/MobileDrawer';
import { Footer } from '../components/navigation/Footer';
import { useApp } from '../context/AppContext';

const MOBILE_TAB_ITEMS = [
  { path: '/', label: 'Home', icon: LayoutDashboard },
  { path: '/identify', label: 'Identify', icon: ScanLine },
  { path: '/herbs', label: 'Catalog', icon: BookOpen },
  { path: '/garden', label: 'Garden', icon: Sprout },
  { path: '/assistant', label: 'Assistant', icon: Sparkles },
];

export default function AppLayout() {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const { settings } = useApp();

  return (
    <div
      className={`min-h-screen flex bg-botanical-canvas text-[#193529] dark:text-botanical-50 ${
        settings.compactMode ? 'text-xs' : 'text-sm'
      }`}
    >
      {/* Floating Green-Glass Desktop & Tablet Sidebar */}
      <Sidebar />

      {/* Mobile Navigation Drawer */}
      <MobileDrawer
        isOpen={mobileMenuOpen}
        onClose={() => setMobileMenuOpen(false)}
      />

      {/* Main Content Column + Global Footer in normal document flow */}
      <div className="flex-1 flex flex-col min-w-0 min-h-screen">
        <TopNavbar onOpenMobileMenu={() => setMobileMenuOpen(true)} />

        <main className="flex-1 px-4 sm:px-6 lg:px-8 pt-5 sm:pt-7 pb-4 max-w-7xl w-full mx-auto">
          <Outlet />
        </main>

        <Footer />
      </div>

      {/* Floating Green-Glass Mobile Bottom Navigation */}
      <nav
        aria-label="Mobile quick navigation"
        className="md:hidden fixed bottom-3 inset-x-3 z-40 glass-surface-strong rounded-full px-2.5 py-1.5 shadow-elevated"
      >
        <div className="grid grid-cols-5 gap-1">
          {MOBILE_TAB_ITEMS.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.path}
                to={item.path}
                end={item.path === '/'}
                className={({ isActive }) =>
                  `flex flex-col items-center justify-center py-1.5 px-1 rounded-full text-[10px] font-semibold transition-all duration-200 ${
                    isActive
                      ? 'bg-gradient-to-br from-[#174C35] to-[#27834A] text-white shadow-sm'
                      : 'text-[#718477] dark:text-sage-300 hover:text-[#174C35] dark:hover:text-white'
                  }`
                }
              >
                <Icon className="w-4 h-4 mb-0.5" />
                <span className="truncate max-w-full">{item.label}</span>
              </NavLink>
            );
          })}
        </div>
      </nav>
    </div>
  );
}
