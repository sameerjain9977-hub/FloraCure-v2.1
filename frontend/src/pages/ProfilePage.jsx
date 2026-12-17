import React, { useState, useEffect } from 'react';
import {
  User,
  Mail,
  Calendar,
  CheckCircle,
  AlertCircle,
  LogOut,
  Lock,
} from 'lucide-react';
import PageHeader from '../components/ui/PageHeader';
import Button from '../components/ui/Button';
import Card, { CardHeader, CardTitle, CardContent } from '../components/ui/Card';
import Badge from '../components/ui/Badge';
import Input from '../components/ui/Input';
import { ConfirmationDialog } from '../components/ui/Modal';
import { useAuth } from '../context/AuthContext';
import { updateProfile, changePassword } from '../services/auth';
import { getGardenStats } from '../services/garden';
import { getScanHistory } from '../services/identification';

export default function ProfilePage() {
  const { user, logout, refreshUser } = useAuth();
  const [fullName, setFullName] = useState(user?.full_name || '');
  const [profileSaving, setProfileSaving] = useState(false);
  const [profileMsg, setProfileMsg] = useState({ text: '', type: '' });

  // Password change form
  const [currentPw, setCurrentPw] = useState('');
  const [newPw, setNewPw] = useState('');
  const [confirmPw, setConfirmPw] = useState('');
  const [pwSaving, setPwSaving] = useState(false);
  const [pwMsg, setPwMsg] = useState({ text: '', type: '' });

  // Activity Stats
  const [userStats, setUserStats] = useState({ scans: 0, gardenPlants: 0 });
  const [showLogoutConfirm, setShowLogoutConfirm] = useState(false);

  useEffect(() => {
    if (user?.full_name) {
      setFullName(user.full_name);
    }
    Promise.all([
      getScanHistory({ page: 1, pageSize: 1 }).catch(() => ({ total: 0 })),
      getGardenStats().catch(() => ({ total_plants: 0 })),
    ]).then(([historyData, gardenData]) => {
      setUserStats({
        scans: historyData.total || 0,
        gardenPlants: gardenData.total_plants || 0,
      });
    });
  }, [user]);

  const handleProfileSubmit = async (e) => {
    e.preventDefault();
    if (!fullName.trim()) return;
    setProfileSaving(true);
    setProfileMsg({ text: '', type: '' });
    try {
      await updateProfile(fullName.trim());
      if (refreshUser) await refreshUser();
      setProfileMsg({ text: 'Profile name successfully updated.', type: 'success' });
    } catch (err) {
      setProfileMsg({
        text: err.response?.data?.detail || 'Failed to update profile.',
        type: 'error',
      });
    } finally {
      setProfileSaving(false);
    }
  };

  const handlePasswordSubmit = async (e) => {
    e.preventDefault();
    if (newPw !== confirmPw) {
      setPwMsg({ text: 'New passwords do not match.', type: 'error' });
      return;
    }
    if (newPw.length < 8) {
      setPwMsg({ text: 'Password must be at least 8 characters long.', type: 'error' });
      return;
    }

    setPwSaving(true);
    setPwMsg({ text: '', type: '' });
    try {
      await changePassword(currentPw, newPw);
      setPwMsg({
        text: 'Password successfully updated. Active refresh tokens have been revoked.',
        type: 'success',
      });
      setCurrentPw('');
      setNewPw('');
      setConfirmPw('');
    } catch (err) {
      setPwMsg({
        text: err.response?.data?.detail || 'Current password incorrect or new password too weak.',
        type: 'error',
      });
    } finally {
      setPwSaving(false);
    }
  };

  return (
    <div className="space-y-6 max-w-4xl mx-auto pb-8">
      <PageHeader
        title="User Account & Profile"
        description="Manage your profile details, monitor authenticated botanical activity, and update account security credentials."
        badge={<Badge variant="botanical">Authenticated</Badge>}
      />

      {/* Account Identity Glass Card */}
      <Card variant="elevated" className="p-6">
        <div className="flex flex-col sm:flex-row items-center sm:items-start gap-5">
          <div className="w-20 h-20 rounded-2xl bg-gradient-to-br from-[#174C35] to-[#27834A] text-white font-extrabold text-2xl flex items-center justify-center shadow-botanical ring-4 ring-white/70 dark:ring-botanical-800 flex-shrink-0">
            {user?.full_name?.charAt(0).toUpperCase() || 'U'}
          </div>

          <div className="flex-1 text-center sm:text-left space-y-1.5 min-w-0">
            <div className="flex flex-wrap items-center justify-center sm:justify-start gap-2">
              <h2 className="text-xl font-extrabold text-[#174C35] dark:text-white">{user?.full_name}</h2>
              <Badge variant={user?.role === 'admin' ? 'primary' : 'secondary'} size="sm">
                {user?.role?.toUpperCase()}
              </Badge>
              {user?.is_verified && <Badge variant="sage" size="sm">Verified</Badge>}
            </div>

            <p className="text-xs text-[#718477] dark:text-sage-300 flex items-center justify-center sm:justify-start space-x-1.5">
              <Mail className="w-3.5 h-3.5 text-[#27834A]" />
              <span>{user?.email}</span>
            </p>

            <p className="text-xs text-[#718477] dark:text-sage-400 flex items-center justify-center sm:justify-start space-x-1.5 pt-0.5">
              <Calendar className="w-3.5 h-3.5" />
              <span>
                Joined: {user?.created_at ? new Date(user.created_at).toLocaleDateString() : 'Active Member'}
              </span>
            </p>
          </div>

          {/* Quick Stats */}
          <div className="flex space-x-6 border-t sm:border-t-0 sm:border-l border-[#174C35]/10 dark:border-botanical-800 pt-4 sm:pt-0 sm:pl-6">
            <div className="text-center">
              <p className="text-2xl font-extrabold text-[#174C35] dark:text-white">{userStats.scans}</p>
              <p className="text-[11px] text-[#718477] dark:text-sage-300 font-semibold">Scans</p>
            </div>
            <div className="text-center">
              <p className="text-2xl font-extrabold text-[#27834A] dark:text-[#A8CDB4]">{userStats.gardenPlants}</p>
              <p className="text-[11px] text-[#718477] dark:text-sage-300 font-semibold">Garden Plants</p>
            </div>
          </div>
        </div>
      </Card>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Profile Name Edit */}
        <Card>
          <CardHeader>
            <CardTitle className="text-base flex items-center space-x-2">
              <User className="w-4 h-4 text-[#27834A]" />
              <span>Profile Details</span>
            </CardTitle>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleProfileSubmit} className="space-y-4">
              {profileMsg.text && (
                <div
                  className={`p-3 rounded-xl text-xs flex items-center space-x-2 border ${
                    profileMsg.type === 'success'
                      ? 'bg-[#EDF5EF] text-[#174C35] border-[#A8CDB4]'
                      : 'bg-rose-50 text-rose-800 border-rose-200'
                  }`}
                >
                  {profileMsg.type === 'success' ? (
                    <CheckCircle className="w-4 h-4 flex-shrink-0 text-[#27834A]" />
                  ) : (
                    <AlertCircle className="w-4 h-4 flex-shrink-0" />
                  )}
                  <span>{profileMsg.text}</span>
                </div>
              )}

              <Input
                label="Full Name"
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                required
              />

              <Input
                label="Email Address (Read-Only)"
                value={user?.email || ''}
                disabled
                className="opacity-70 cursor-not-allowed"
              />

              <Button type="submit" loading={profileSaving} size="sm">
                Update Profile
              </Button>
            </form>
          </CardContent>
        </Card>

        {/* Password Change */}
        <Card>
          <CardHeader>
            <CardTitle className="text-base flex items-center space-x-2">
              <Lock className="w-4 h-4 text-[#27834A]" />
              <span>Change Account Password</span>
            </CardTitle>
          </CardHeader>
          <CardContent>
            <form onSubmit={handlePasswordSubmit} className="space-y-4">
              {pwMsg.text && (
                <div
                  className={`p-3 rounded-xl text-xs flex items-center space-x-2 border ${
                    pwMsg.type === 'success'
                      ? 'bg-[#EDF5EF] text-[#174C35] border-[#A8CDB4]'
                      : 'bg-rose-50 text-rose-800 border-rose-200'
                  }`}
                >
                  {pwMsg.type === 'success' ? (
                    <CheckCircle className="w-4 h-4 flex-shrink-0 text-[#27834A]" />
                  ) : (
                    <AlertCircle className="w-4 h-4 flex-shrink-0" />
                  )}
                  <span>{pwMsg.text}</span>
                </div>
              )}

              <Input
                label="Current Password *"
                type="password"
                value={currentPw}
                onChange={(e) => setCurrentPw(e.target.value)}
                required
              />

              <Input
                label="New Password *"
                type="password"
                value={newPw}
                onChange={(e) => setNewPw(e.target.value)}
                helperText="Min 8 chars, 1 upper, 1 lower, 1 digit."
                required
              />

              <Input
                label="Confirm New Password *"
                type="password"
                value={confirmPw}
                onChange={(e) => setConfirmPw(e.target.value)}
                required
              />

              <Button type="submit" loading={pwSaving} size="sm">
                Change Password
              </Button>
            </form>
          </CardContent>
        </Card>
      </div>

      {/* Sign Out Card */}
      <Card className="border-rose-200/70 dark:border-rose-900/50">
        <CardContent className="p-4 sm:p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div>
            <h4 className="text-sm font-bold text-rose-800 dark:text-rose-300">Sign Out of Active Session</h4>
            <p className="text-xs text-[#718477] dark:text-sage-400">
              Revokes your active refresh token on the FloraCure server.
            </p>
          </div>
          <Button
            variant="outline"
            size="sm"
            className="text-rose-600 border-rose-200 hover:bg-rose-50 dark:hover:bg-rose-950/50 self-start sm:self-center"
            icon={LogOut}
            onClick={() => setShowLogoutConfirm(true)}
          >
            Sign Out
          </Button>
        </CardContent>
      </Card>

      <ConfirmationDialog
        isOpen={showLogoutConfirm}
        onClose={() => setShowLogoutConfirm(false)}
        onConfirm={logout}
        title="Sign Out of FloraCure?"
        message="Are you sure you want to sign out?"
        confirmText="Sign Out"
        danger
      />
    </div>
  );
}
