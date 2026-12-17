import React, { useState } from 'react';
import {
  Palette,
  Layout,
  Bell,
  Eye,
  RotateCcw,
  Shield,
  CheckCircle,
} from 'lucide-react';
import { useApp } from '../context/AppContext';
import { useAuth } from '../context/AuthContext';
import { saveUserPreferences } from '../services/auth';
import { PageHeader } from '../components/ui/PageHeader';
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from '../components/ui/Card';
import { Toggle } from '../components/ui/Toggle';
import { Select } from '../components/ui/Input';
import { Button } from '../components/ui/Button';
import { ConfirmationDialog } from '../components/ui/Modal';
import { Badge } from '../components/ui/Badge';

export default function SettingsPage() {
  const { settings, updateSettings, resetSettings } = useApp();
  const { isAuthenticated } = useAuth();
  const [showResetConfirm, setShowResetConfirm] = useState(false);
  const [saveBanner, setSaveBanner] = useState(false);

  const handleUpdate = (key, value) => {
    updateSettings(key, value);
    if (isAuthenticated) {
      saveUserPreferences({ [key]: value }).catch(() => {});
    }
    setSaveBanner(true);
    setTimeout(() => setSaveBanner(false), 2500);
  };

  return (
    <div className="space-y-6 max-w-4xl mx-auto pb-8">
      <PageHeader
        title="Preferences & Settings"
        description="Customize your FloraCure theme, workspace density, and accessibility options. Signed-in accounts sync preferences across sessions."
        badge={<Badge variant="botanical">v2.1 Client</Badge>}
        actions={
          <Button
            variant="outline"
            size="sm"
            icon={RotateCcw}
            onClick={() => setShowResetConfirm(true)}
          >
            Reset to Default
          </Button>
        }
      />

      {saveBanner && (
        <div className="p-3.5 glass-tint-emerald text-[#174C35] dark:text-emerald-200 rounded-2xl text-xs font-semibold flex items-center space-x-2">
          <CheckCircle className="w-4 h-4 text-[#27834A] flex-shrink-0" />
          <span>
            {isAuthenticated
              ? 'Preference updated and synced to your account.'
              : 'Preference updated and saved locally.'}
          </span>
        </div>
      )}

      {/* 1. Appearance Preferences */}
      <Card>
        <CardHeader>
          <div className="flex items-center space-x-2.5">
            <Palette className="w-5 h-5 text-[#27834A]" />
            <CardTitle>Appearance & Theme</CardTitle>
          </div>
          <CardDescription>
            Choose between Botanical Light (Green Glass), Botanical Dark, or follow your OS theme.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4 pt-1">
          <div className="max-w-xs">
            <Select
              label="Interface Theme"
              value={settings.theme}
              onChange={(val) => handleUpdate('theme', val)}
              options={[
                { value: 'system', label: 'System Default' },
                { value: 'light', label: 'Botanical Light (Green Glass)' },
                { value: 'dark', label: 'Botanical Dark (Emerald Night)' },
              ]}
              helperText="Updates background translucency, glass surfaces, and contrast."
            />
          </div>
        </CardContent>
      </Card>

      {/* 2. Layout & Density */}
      <Card>
        <CardHeader>
          <div className="flex items-center space-x-2.5">
            <Layout className="w-5 h-5 text-[#27834A]" />
            <CardTitle>Layout & Workspace Density</CardTitle>
          </div>
          <CardDescription>
            Configure navigation sidebar behavior and screen density.
          </CardDescription>
        </CardHeader>
        <CardContent className="divide-y divide-[#174C35]/10 dark:divide-botanical-800/60 pt-1">
          <Toggle
            label="Compact Display Mode"
            description="Reduces typography scale slightly for higher information density on desktop screens."
            checked={settings.compactMode}
            onChange={(checked) => handleUpdate('compactMode', checked)}
          />

          <Toggle
            label="Default Collapsed Sidebar"
            description="Start desktop sessions with the compact icon-only sidebar rail."
            checked={settings.sidebarCollapsed}
            onChange={(checked) => handleUpdate('sidebarCollapsed', checked)}
          />
        </CardContent>
      </Card>

      {/* 3. Notification Preferences */}
      <Card>
        <CardHeader>
          <div className="flex items-center space-x-2.5">
            <Bell className="w-5 h-5 text-[#27834A]" />
            <CardTitle>Notifications & In-App Alerts</CardTitle>
          </div>
          <CardDescription>
            Control in-app banners for garden reminders and plant scan completions.
          </CardDescription>
        </CardHeader>
        <CardContent className="pt-1">
          <Toggle
            label="Scan & Garden Alerts"
            description="Display in-app confirmation banners when scans finish or care logs save."
            checked={settings.notificationsEnabled}
            onChange={(checked) => handleUpdate('notificationsEnabled', checked)}
          />
        </CardContent>
      </Card>

      {/* 4. Accessibility Preferences */}
      <Card>
        <CardHeader>
          <div className="flex items-center space-x-2.5">
            <Eye className="w-5 h-5 text-[#27834A]" />
            <CardTitle>Accessibility Standards</CardTitle>
          </div>
          <CardDescription>
            Tailor motion and surface contrast for comfortable reading.
          </CardDescription>
        </CardHeader>
        <CardContent className="divide-y divide-[#174C35]/10 dark:divide-botanical-800/60 pt-1">
          <Toggle
            label="Reduced Motion"
            description="Disables hover lifts and UI transition animations across the platform."
            checked={settings.reducedMotion}
            onChange={(checked) => handleUpdate('reducedMotion', checked)}
          />

          <Toggle
            label="High Contrast Typography"
            description="Increases surface opacity and border definition for enhanced legibility."
            checked={settings.highContrast}
            onChange={(checked) => handleUpdate('highContrast', checked)}
          />
        </CardContent>
      </Card>

      {/* 5. Account & Security Notice */}
      <Card variant="emerald" className="p-4 text-xs flex items-start space-x-3">
        <Shield className="w-5 h-5 text-[#27834A] mt-0.5 flex-shrink-0" />
        <div>
          <h4 className="font-bold text-[#174C35] dark:text-white mb-0.5">Account & Security Management</h4>
          <p className="text-[#193529]/85 dark:text-sage-200 leading-relaxed">
            To update your display name, change your password, or review active sessions, visit your <strong>My Profile</strong> page. Passwords are protected with Argon2id hashing and password changes revoke active refresh tokens.
          </p>
        </div>
      </Card>

      <ConfirmationDialog
        isOpen={showResetConfirm}
        onClose={() => setShowResetConfirm(false)}
        onConfirm={() => {
          resetSettings();
          setSaveBanner(true);
          setTimeout(() => setSaveBanner(false), 2000);
        }}
        title="Reset Preferences to Default?"
        message="This will restore all appearance, density, and accessibility settings to their initial configuration."
        confirmText="Reset All"
        danger
      />
    </div>
  );
}
