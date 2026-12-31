import React, { useState, useEffect, useCallback } from 'react';
import {
  Shield,
  Users,
  BookOpen,
  Layers,
  Inbox,
  CheckCircle,
  XCircle,
  Search,
  Edit2,
  ScanLine,
  Activity,
  Cpu,
  Database,
  RefreshCw,
  AlertCircle,
  Sprout,
  Lock,
} from 'lucide-react';
import PageHeader from '../components/ui/PageHeader';
import Button from '../components/ui/Button';
import Card, { CardHeader, CardTitle, CardDescription, CardContent, StatCard } from '../components/ui/Card';
import Badge from '../components/ui/Badge';
import EmptyState from '../components/ui/EmptyState';
import LoadingSkeleton from '../components/ui/LoadingSkeleton';
import Modal, { ConfirmationDialog } from '../components/ui/Modal';
import BotanicalImage from '../components/ui/BotanicalImage';
import { useAuth } from '../context/AuthContext';
import {
  getAdminStats,
  getAdminUsers,
  updateUserStatus,
  getAdminSubmissions,
  updateHerbMetadata,
  getAdminSystemStatus,
  getAdminActivity,
  getKnowledgeCandidates,
  createKnowledgeEnrichment,
  reviewKnowledgeCandidate,
  getBackgroundTrainingStatus,
  startBackgroundTraining,
  promoteTrainedCandidate,
  rollbackModelCheckpoint,
} from '../services/admin';
import { reviewSubmission } from '../services/submissions';
import { getHerbs } from '../services/herbs';
import { resolveBackendAsset } from '../services/apiBase';

export default function AdminPage() {
  const { user, isAdmin } = useAuth();
  const [activeTab, setActiveTab] = useState('stats'); // stats, users, submissions, catalog, activity, system

  const [stats, setStats] = useState(null);
  const [statsLoading, setStatsLoading] = useState(true);

  const [users, setUsers] = useState([]);
  const [usersTotal, setUsersTotal] = useState(0);
  const [userSearch, setUserSearch] = useState('');
  const [userRoleFilter, setUserRoleFilter] = useState('');
  const [userStatusFilter, setUserStatusFilter] = useState('');
  const [usersLoading, setUsersLoading] = useState(false);
  const [userToToggle, setUserToToggle] = useState(null);

  const [submissions, setSubmissions] = useState([]);
  const [subFilter, setSubFilter] = useState('');
  const [subLoading, setSubLoading] = useState(false);
  const [selectedSub, setSelectedSub] = useState(null);
  const [reviewAction, setReviewAction] = useState('approved');
  const [reviewFeedback, setReviewFeedback] = useState('');
  const [submittingReview, setSubmittingReview] = useState(false);
  const [reviewConfirmOpen, setReviewConfirmOpen] = useState(false);

  const [herbs, setHerbs] = useState([]);
  const [herbSearch, setHerbSearch] = useState('');
  const [herbSupportFilter, setHerbSupportFilter] = useState('all'); // all, model, reference
  const [catalogLoading, setCatalogLoading] = useState(false);
  const [herbToEdit, setHerbToEdit] = useState(null);
  const [savingHerb, setSavingHerb] = useState(false);
  const [herbEditForm, setHerbEditForm] = useState({
    description: '',
    traditional_uses: '',
    preparation_methods: '',
    safety_precautions: '',
    contraindications: '',
    synonyms: '',
    attribution: '',
  });

  const [activityItems, setActivityItems] = useState([]);
  const [activityLoading, setActivityLoading] = useState(false);

  const [systemStatus, setSystemStatus] = useState(null);
  const [systemLoading, setSystemLoading] = useState(false);

  // Knowledge Enrichment & Background Training State
  const [candidates, setCandidates] = useState([]);
  const [enrichForm, setEnrichForm] = useState({
    source_type: 'herb',
    source_ref: 'Tulsi',
    title: '',
    raw_text: '',
  });
  const [enriching, setEnriching] = useState(false);
  const [trainingStatus, setTrainingStatus] = useState(null);
  const [startingTraining, setStartingTraining] = useState(false);
  const [trainTarget, setTrainTarget] = useState('disease');
  const [trainEpochs, setTrainEpochs] = useState(3);

  const [banner, setBanner] = useState('');
  const [errorBanner, setErrorBanner] = useState('');

  const triggerBanner = (msg) => {
    setErrorBanner('');
    setBanner(msg);
    setTimeout(() => setBanner(''), 3500);
  };

  const triggerError = (msg) => {
    setBanner('');
    setErrorBanner(msg);
  };

  const loadStats = useCallback(async () => {
    setStatsLoading(true);
    try {
      const data = await getAdminStats();
      setStats(data);
    } catch (err) {
      triggerError(err.response?.data?.detail || 'Failed to load admin overview statistics.');
    } finally {
      setStatsLoading(false);
    }
  }, []);

  const loadUsers = useCallback(async () => {
    setUsersLoading(true);
    try {
      const isActiveParam =
        userStatusFilter === 'active' ? true : userStatusFilter === 'inactive' ? false : null;
      const data = await getAdminUsers({
        q: userSearch,
        role: userRoleFilter,
        isActive: isActiveParam,
        page: 1,
        pageSize: 50,
      });
      setUsers(data.items || []);
      setUsersTotal(data.total ?? 0);
    } catch (err) {
      triggerError(err.response?.data?.detail || 'Failed to load registered users.');
    } finally {
      setUsersLoading(false);
    }
  }, [userSearch, userRoleFilter, userStatusFilter]);

  const loadSubmissions = useCallback(async () => {
    setSubLoading(true);
    try {
      const data = await getAdminSubmissions(subFilter);
      setSubmissions(Array.isArray(data) ? data : []);
    } catch (err) {
      triggerError(err.response?.data?.detail || 'Failed to load specimen submissions.');
    } finally {
      setSubLoading(false);
    }
  }, [subFilter]);

  const loadCatalog = useCallback(async () => {
    setCatalogLoading(true);
    try {
      const data = await getHerbs({ page: 1, pageSize: 60 });
      setHerbs(data.items || []);
    } catch (err) {
      triggerError(err.response?.data?.detail || 'Failed to load botanical catalog records.');
    } finally {
      setCatalogLoading(false);
    }
  }, []);

  const loadActivity = useCallback(async () => {
    setActivityLoading(true);
    try {
      const data = await getAdminActivity(25);
      setActivityItems(data.items || []);
    } catch (err) {
      triggerError(err.response?.data?.detail || 'Failed to load platform activity.');
    } finally {
      setActivityLoading(false);
    }
  }, []);

  const loadSystemStatus = useCallback(async () => {
    setSystemLoading(true);
    try {
      const [statusData, candData, trnData] = await Promise.all([
        getAdminSystemStatus(),
        getKnowledgeCandidates().catch(() => ({ items: [] })),
        getBackgroundTrainingStatus().catch(() => null),
      ]);
      setSystemStatus(statusData);
      setCandidates(candData?.items || []);
      setTrainingStatus(trnData);
    } catch (err) {
      triggerError(err.response?.data?.detail || 'Failed to load system and AI diagnostics.');
    } finally {
      setSystemLoading(false);
    }
  }, []);

  const handleEnrichSubmit = async (e) => {
    e.preventDefault();
    setEnriching(true);
    try {
      const created = await createKnowledgeEnrichment({
        source_type: enrichForm.source_type,
        source_ref: enrichForm.source_ref || 'custom',
        title: enrichForm.title || undefined,
        raw_text: enrichForm.raw_text || undefined,
      });
      triggerBanner(`Draft ${created.id} queued for verification (${created.provider_used}).`);
      setEnrichForm((f) => ({ ...f, title: '', raw_text: '' }));
      loadSystemStatus();
    } catch (err) {
      triggerError(err.response?.data?.detail || 'Failed to generate knowledge enrichment draft.');
    } finally {
      setEnriching(false);
    }
  };

  const handleReviewCandidate = async (candidateId, decision) => {
    try {
      await reviewKnowledgeCandidate(candidateId, decision);
      triggerBanner(`Knowledge candidate ${candidateId} ${decision}.`);
      loadSystemStatus();
    } catch (err) {
      triggerError(err.response?.data?.detail || 'Failed to review knowledge candidate.');
    }
  };

  const handleStartTraining = async () => {
    setStartingTraining(true);
    try {
      const job = await startBackgroundTraining({
        target: trainTarget,
        epochs: Number(trainEpochs) || 3,
        batch_size: 32,
        learning_rate: 0.0004,
        dataset_tier: trainTarget === 'disease' ? 'cc0_disease' : 'commercial',
      });
      triggerBanner(`Background training ${job.job_id} started (${trainTarget}). Live inference remains unaffected.`);
      loadSystemStatus();
    } catch (err) {
      triggerError(err.response?.data?.detail || 'Could not start background training.');
    } finally {
      setStartingTraining(false);
    }
  };

  const handlePromoteJob = async (jobId) => {
    try {
      await promoteTrainedCandidate(jobId, false);
      triggerBanner(`Candidate from ${jobId} promoted cleanly with previous checkpoint backed up.`);
      loadSystemStatus();
    } catch (err) {
      triggerError(err.response?.data?.detail || 'Promotion failed validation or checkpoint checks.');
    }
  };

  const handleRollback = async (target) => {
    try {
      const res = await rollbackModelCheckpoint(target);
      triggerBanner(`Rolled back ${target} model to ${res.restored_backup}.`);
      loadSystemStatus();
    } catch (err) {
      triggerError(err.response?.data?.detail || `Rollback unavailable for ${target}.`);
    }
  };

  useEffect(() => {
    if (isAdmin) {
      loadStats();
      loadActivity();
    }
  }, [isAdmin, loadStats, loadActivity]);

  useEffect(() => {
    if (!isAdmin) return;
    if (activeTab === 'users') loadUsers();
    if (activeTab === 'submissions') loadSubmissions();
    if (activeTab === 'catalog') loadCatalog();
    if (activeTab === 'activity') loadActivity();
    if (activeTab === 'system') loadSystemStatus();
  }, [activeTab, isAdmin, loadUsers, loadSubmissions, loadCatalog, loadActivity, loadSystemStatus]);

  if (!isAdmin) {
    return (
      <div className="max-w-md mx-auto py-16 text-center space-y-4">
        <div className="w-16 h-16 rounded-2xl bg-rose-100 text-rose-800 flex items-center justify-center mx-auto">
          <Shield className="w-8 h-8" />
        </div>
        <h2 className="text-xl font-bold text-[#193529] dark:text-white">Restricted Administration Area</h2>
        <p className="text-xs text-[#718477] dark:text-sage-300">
          This panel is restricted strictly to users with administrator privileges.
        </p>
      </div>
    );
  }

  const handleToggleUser = async () => {
    if (!userToToggle) return;
    try {
      await updateUserStatus(userToToggle.id, !userToToggle.is_active);
      triggerBanner(
        `User ${userToToggle.email} ${userToToggle.is_active ? 'deactivated' : 'reactivated'}.`
      );
      setUserToToggle(null);
      loadUsers();
      loadStats();
    } catch (err) {
      setUserToToggle(null);
      triggerError(err.response?.data?.detail || 'Failed to update user account status.');
    }
  };

  const handleReviewFormSubmit = (e) => {
    e.preventDefault();
    if (!selectedSub) return;
    setReviewConfirmOpen(true);
  };

  const handleConfirmedReviewSubmit = async () => {
    if (!selectedSub) return;
    setSubmittingReview(true);
    try {
      await reviewSubmission(selectedSub.id, {
        status: reviewAction,
        adminFeedback: reviewFeedback,
      });
      triggerBanner(`Submission "${selectedSub.proposed_name}" marked ${reviewAction}.`);
      setSelectedSub(null);
      setReviewFeedback('');
      loadSubmissions();
      loadStats();
      loadActivity();
    } catch (err) {
      triggerError(err.response?.data?.detail || 'Failed to submit review decision.');
    } finally {
      setSubmittingReview(false);
    }
  };

  const handleHerbEditSubmit = async (e) => {
    e.preventDefault();
    if (!herbToEdit) return;
    setSavingHerb(true);
    try {
      await updateHerbMetadata(herbToEdit.id, herbEditForm);
      triggerBanner(`Botanical metadata for "${herbToEdit.common_name}" updated.`);
      setHerbToEdit(null);
      loadCatalog();
    } catch (err) {
      triggerError(err.response?.data?.detail || 'Failed to update herb metadata.');
    } finally {
      setSavingHerb(false);
    }
  };

  const filteredHerbs = herbs.filter((h) => {
    if (herbSupportFilter === 'model' && !h.is_model_supported) return false;
    if (herbSupportFilter === 'reference' && h.is_model_supported) return false;
    if (!herbSearch.trim()) return true;
    const q = herbSearch.toLowerCase();
    return (
      h.common_name?.toLowerCase().includes(q) ||
      h.scientific_name?.toLowerCase().includes(q) ||
      h.family?.toLowerCase().includes(q)
    );
  });

  const tabs = [
    { id: 'stats', label: 'Overview', icon: Layers },
    { id: 'users', label: 'Users', icon: Users },
    { id: 'submissions', label: 'Submissions', icon: Inbox },
    { id: 'catalog', label: 'Plant Catalog', icon: BookOpen },
    { id: 'activity', label: 'Activity', icon: Activity },
    { id: 'system', label: 'AI & System', icon: Cpu },
  ];

  return (
    <div className="space-y-6 max-w-7xl mx-auto pb-24 md:pb-8">
      <PageHeader
        title="FloraCure Administration"
        description="System governance, user account management, specimen moderation, botanical catalog curation, and runtime diagnostics."
        badge={<Badge variant="primary">Administrator Privileges Active</Badge>}
        actions={
          <Button
            size="sm"
            variant="outline"
            icon={RefreshCw}
            onClick={() => {
              loadStats();
              if (activeTab === 'users') loadUsers();
              if (activeTab === 'submissions') loadSubmissions();
              if (activeTab === 'catalog') loadCatalog();
              if (activeTab === 'activity') loadActivity();
              if (activeTab === 'system') loadSystemStatus();
            }}
          >
            Refresh
          </Button>
        }
      />

      {banner && (
        <div className="p-3.5 glass-tint-emerald text-[#174C35] dark:text-emerald-200 rounded-2xl text-xs sm:text-sm font-semibold flex items-center space-x-2">
          <CheckCircle className="w-4 h-4 text-[#27834A] flex-shrink-0" />
          <span>{banner}</span>
        </div>
      )}

      {errorBanner && (
        <div className="p-3.5 bg-rose-50/90 dark:bg-rose-950/50 border border-rose-200 dark:border-rose-800 text-rose-800 dark:text-rose-200 rounded-2xl text-xs sm:text-sm font-semibold flex items-center justify-between gap-3">
          <div className="flex items-center space-x-2">
            <AlertCircle className="w-4 h-4 text-rose-600 flex-shrink-0" />
            <span>{errorBanner}</span>
          </div>
          <button
            type="button"
            onClick={() => setErrorBanner('')}
            className="text-xs underline hover:no-underline flex-shrink-0"
          >
            Dismiss
          </button>
        </div>
      )}

      {/* Responsive Green Glass Navigation Tabs */}
      <Card className="p-2 flex flex-wrap gap-1.5 sm:gap-2">
        {tabs.map((tab) => {
          const Icon = tab.icon;
          const active = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              type="button"
              onClick={() => setActiveTab(tab.id)}
              className={`px-3.5 py-2 rounded-xl text-xs sm:text-sm font-semibold transition-all flex items-center space-x-2 ${active
                ? 'bg-gradient-to-r from-[#174C35] to-[#27834A] text-white shadow-botanical'
                : 'text-[#718477] dark:text-sage-300 hover:bg-[#EDF5EF] dark:hover:bg-botanical-900 hover:text-[#174C35] dark:hover:text-white'
                }`}
            >
              <Icon className="w-4 h-4" />
              <span>{tab.label}</span>
              {tab.id === 'submissions' && stats?.pending_submissions > 0 && (
                <span
                  className={`px-1.5 py-0.5 text-[10px] rounded-full font-bold ${active ? 'bg-white/20 text-white' : 'bg-amber-100 text-amber-800'
                    }`}
                >
                  {stats.pending_submissions}
                </span>
              )}
            </button>
          );
        })}
      </Card>

      {/* Tab 1: Overview Stats */}
      {activeTab === 'stats' && (
        <div className="space-y-6">
          {statsLoading || !stats ? (
            <LoadingSkeleton count={4} />
          ) : (
            <>
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
                <StatCard
                  icon={Users}
                  label="Registered Users"
                  value={stats.total_users}
                  hint={`${stats.active_users} active accounts`}
                  tone="emerald"
                />
                <StatCard
                  icon={ScanLine}
                  label="Plant Scans"
                  value={stats.total_scans}
                  hint="Total recorded identifications"
                  tone="forest"
                />
                <StatCard
                  icon={BookOpen}
                  label="Plant Catalog"
                  value={stats.total_herbs}
                  hint={`${stats.model_supported_herbs} Vision • ${stats.regional_reference_herbs} Reference`}
                  tone="sky"
                />
                <StatCard
                  icon={Sprout}
                  label="Garden Plants"
                  value={stats.total_garden_plants}
                  hint="User garden entries"
                  tone="emerald"
                />
                <StatCard
                  icon={Inbox}
                  label="Submissions"
                  value={stats.total_submissions}
                  hint={`${stats.pending_submissions} pending review`}
                  tone={stats.pending_submissions > 0 ? 'amber' : 'emerald'}
                />
              </div>

              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                <Card>
                  <CardHeader>
                    <CardTitle className="text-base">Governance Quick Actions</CardTitle>
                    <CardDescription>Jump directly to active moderation and oversight tools.</CardDescription>
                  </CardHeader>
                  <CardContent className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-1">
                    <Button variant="outline" icon={Users} onClick={() => setActiveTab('users')} className="justify-start">
                      Manage User Accounts
                    </Button>
                    <Button variant="outline" icon={Inbox} onClick={() => setActiveTab('submissions')} className="justify-start">
                      Review Submissions ({stats.pending_submissions})
                    </Button>
                    <Button variant="outline" icon={BookOpen} onClick={() => setActiveTab('catalog')} className="justify-start">
                      Curate Plant Catalog
                    </Button>
                    <Button variant="outline" icon={Cpu} onClick={() => setActiveTab('system')} className="justify-start">
                      Inspect AI &amp; System Health
                    </Button>
                  </CardContent>
                </Card>

                <Card>
                  <CardHeader className="flex flex-row items-center justify-between">
                    <div>
                      <CardTitle className="text-base">Recent Platform Activity</CardTitle>
                      <CardDescription>Latest registrations, scans, and submissions.</CardDescription>
                    </div>
                    <Button size="sm" variant="ghost" onClick={() => setActiveTab('activity')}>
                      View All
                    </Button>
                  </CardHeader>
                  <CardContent className="space-y-2.5 pt-1">
                    {activityLoading ? (
                      <LoadingSkeleton lines={3} />
                    ) : activityItems.length === 0 ? (
                      <p className="text-xs text-[#718477]">No recent platform activity recorded.</p>
                    ) : (
                      activityItems.slice(0, 4).map((ev, idx) => (
                        <div
                          key={`${ev.event_type}-${idx}`}
                          className="p-3 rounded-xl bg-white/70 dark:bg-botanical-900/50 border border-[#A8CDB4]/40 dark:border-botanical-800 flex items-center justify-between gap-3 text-xs"
                        >
                          <div className="min-w-0">
                            <p className="font-bold text-[#193529] dark:text-white truncate">{ev.title}</p>
                            <p className="text-[11px] text-[#718477] dark:text-sage-400 truncate">
                              {ev.actor_email || 'System'} • {ev.detail}
                            </p>
                          </div>
                          <Badge
                            variant={ev.status === 'pending' ? 'warning' : ev.status === 'deactivated' ? 'danger' : 'sage'}
                            size="sm"
                          >
                            {ev.status}
                          </Badge>
                        </div>
                      ))
                    )}
                  </CardContent>
                </Card>
              </div>
            </>
          )}
        </div>
      )}

      {/* Tab 2: Users */}
      {activeTab === 'users' && (
        <div className="space-y-4">
          <Card className="p-3.5 flex flex-col lg:flex-row gap-3 items-stretch lg:items-center justify-between">
            <div className="flex flex-col sm:flex-row gap-3 flex-1">
              <div className="relative flex-1 sm:max-w-xs">
                <Search className="w-4 h-4 text-[#718477] absolute left-3.5 top-1/2 -translate-y-1/2" />
                <input
                  type="text"
                  placeholder="Search by name or email..."
                  value={userSearch}
                  onChange={(e) => setUserSearch(e.target.value)}
                  onKeyDown={(e) => e.key === 'Enter' && loadUsers()}
                  className="w-full pl-10 pr-3.5 py-2 text-xs sm:text-sm rounded-xl border border-[#A8CDB4]/65 dark:border-botanical-700 bg-white/80 dark:bg-botanical-950/70 text-[#193529] dark:text-white focus:outline-none focus:ring-2 focus:ring-[#329B68]/35"
                />
              </div>

              <select
                value={userRoleFilter}
                onChange={(e) => setUserRoleFilter(e.target.value)}
                aria-label="Filter users by role"
                className="px-3 py-2 text-xs sm:text-sm rounded-xl border border-[#A8CDB4]/65 dark:border-botanical-700 bg-white/80 dark:bg-botanical-950/70 text-[#193529] dark:text-white"
              >
                <option value="">All Roles</option>
                <option value="admin">Administrators</option>
                <option value="user">Standard Users</option>
              </select>

              <select
                value={userStatusFilter}
                onChange={(e) => setUserStatusFilter(e.target.value)}
                aria-label="Filter users by status"
                className="px-3 py-2 text-xs sm:text-sm rounded-xl border border-[#A8CDB4]/65 dark:border-botanical-700 bg-white/80 dark:bg-botanical-950/70 text-[#193529] dark:text-white"
              >
                <option value="">All Statuses</option>
                <option value="active">Active Only</option>
                <option value="inactive">Deactivated Only</option>
              </select>
            </div>

            <div className="flex items-center justify-between sm:justify-end gap-3">
              <span className="text-xs font-semibold text-[#718477] dark:text-sage-300">
                {usersTotal} matched
              </span>
              <Button size="sm" onClick={loadUsers}>
                Apply Filter
              </Button>
            </div>
          </Card>

          {usersLoading ? (
            <LoadingSkeleton count={4} />
          ) : users.length === 0 ? (
            <EmptyState
              icon={Users}
              title="No matching accounts"
              description="Adjust your search query, role filter, or active status filter."
              actionText="Clear Filters"
              onAction={() => {
                setUserSearch('');
                setUserRoleFilter('');
                setUserStatusFilter('');
              }}
            />
          ) : (
            <Card className="overflow-hidden">
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs min-w-[640px]">
                  <thead className="bg-[#EDF5EF]/80 dark:bg-botanical-900/70 border-b border-[#174C35]/10 dark:border-botanical-800 text-[#718477] dark:text-sage-300 uppercase tracking-wider font-bold">
                    <tr>
                      <th className="px-4 py-3.5">User</th>
                      <th className="px-4 py-3.5">Role</th>
                      <th className="px-4 py-3.5">Status</th>
                      <th className="px-4 py-3.5">Activity</th>
                      <th className="px-4 py-3.5">Registered</th>
                      <th className="px-4 py-3.5 text-right">Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#174C35]/10 dark:divide-botanical-800/60">
                    {users.map((u) => (
                      <tr key={u.id} className="hover:bg-[#EDF5EF]/45 dark:hover:bg-botanical-900/40 transition-colors">
                        <td className="px-4 py-3">
                          <p className="font-bold text-[#193529] dark:text-white">{u.full_name}</p>
                          <p className="text-[#718477] dark:text-sage-400 text-[11px]">{u.email}</p>
                        </td>
                        <td className="px-4 py-3">
                          <Badge variant={u.role === 'admin' ? 'primary' : 'secondary'} size="sm">
                            {u.role}
                          </Badge>
                        </td>
                        <td className="px-4 py-3">
                          <Badge variant={u.is_active ? 'sage' : 'danger'} size="sm">
                            {u.is_active ? 'Active' : 'Deactivated'}
                          </Badge>
                        </td>
                        <td className="px-4 py-3 text-[#718477] dark:text-sage-300">
                          {u.scans_count} scans • {u.garden_plants_count} plants • {u.submissions_count} subs
                        </td>
                        <td className="px-4 py-3 text-[#718477] dark:text-sage-400">
                          {new Date(u.created_at).toLocaleDateString()}
                        </td>
                        <td className="px-4 py-3 text-right">
                          {u.id === user?.id ? (
                            <span className="text-[11px] font-semibold text-[#718477] dark:text-sage-400">
                              Current Admin
                            </span>
                          ) : (
                            <Button
                              size="sm"
                              variant={u.is_active ? 'outline' : 'secondary'}
                              onClick={() => setUserToToggle(u)}
                            >
                              {u.is_active ? 'Deactivate' : 'Activate'}
                            </Button>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Card>
          )}
        </div>
      )}

      {/* Tab 3: Submissions */}
      {activeTab === 'submissions' && (
        <div className="space-y-4">
          <Card className="p-3.5 flex flex-wrap gap-3 items-center justify-between">
            <span className="text-xs font-bold text-[#193529] dark:text-white">Filter by Status:</span>
            <div className="flex flex-wrap gap-2">
              {['', 'pending', 'approved', 'rejected'].map((st) => (
                <button
                  key={st}
                  type="button"
                  onClick={() => setSubFilter(st)}
                  className={`text-xs px-3.5 py-1.5 rounded-xl capitalize font-semibold transition-all ${subFilter === st
                    ? 'bg-gradient-to-r from-[#174C35] to-[#27834A] text-white shadow-sm'
                    : 'bg-[#EDF5EF] dark:bg-botanical-900 text-[#193529] dark:text-sage-200 hover:bg-[#DCECE0]'
                    }`}
                >
                  {st || 'All'}
                </button>
              ))}
            </div>
          </Card>

          {subLoading ? (
            <LoadingSkeleton count={4} />
          ) : submissions.length === 0 ? (
            <EmptyState
              icon={Inbox}
              title="No submissions in this view"
              description="User-submitted plant specimens will appear here for curator review."
            />
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {submissions.map((sub) => (
                <Card key={sub.id} hover className="p-4 flex flex-col justify-between space-y-3">
                  <div className="space-y-2.5">
                    <div className="h-40 rounded-xl bg-[#EDF5EF] overflow-hidden border border-[#A8CDB4]/40">
                      <img
                        src={resolveBackendAsset(sub.image_path)}
                        alt={sub.proposed_name}
                        className="w-full h-full object-cover"
                      />
                    </div>
                    <div className="flex justify-between items-start gap-2">
                      <h4 className="font-bold text-[#193529] dark:text-white text-sm">{sub.proposed_name}</h4>
                      <Badge
                        variant={
                          sub.status === 'approved'
                            ? 'sage'
                            : sub.status === 'rejected'
                              ? 'danger'
                              : 'warning'
                        }
                        size="sm"
                      >
                        {sub.status}
                      </Badge>
                    </div>
                    {sub.scientific_name && (
                      <p className="text-xs italic text-[#27834A] dark:text-[#A8CDB4]">{sub.scientific_name}</p>
                    )}
                    {sub.user_notes && (
                      <p className="text-xs text-[#718477] dark:text-sage-300 line-clamp-2">{sub.user_notes}</p>
                    )}
                    {sub.admin_feedback && (
                      <p className="text-[11px] text-[#174C35] dark:text-sage-200 bg-[#EDF5EF]/75 dark:bg-botanical-900/60 px-2.5 py-1.5 rounded-lg">
                        Review note: {sub.admin_feedback}
                      </p>
                    )}
                  </div>

                  {sub.status === 'pending' && (
                    <Button
                      size="sm"
                      onClick={() => {
                        setSelectedSub(sub);
                        setReviewAction('approved');
                        setReviewFeedback('');
                      }}
                      className="w-full"
                    >
                      Review Submission
                    </Button>
                  )}
                </Card>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Tab 4: Catalog */}
      {activeTab === 'catalog' && (
        <div className="space-y-4">
          <Card className="p-3.5 flex flex-col lg:flex-row gap-3 items-stretch lg:items-center justify-between">
            <div className="flex flex-col sm:flex-row gap-3 flex-1">
              <div className="relative flex-1 sm:max-w-sm">
                <Search className="w-4 h-4 text-[#718477] absolute left-3.5 top-1/2 -translate-y-1/2" />
                <input
                  type="text"
                  placeholder="Filter catalog by name, Latin name, or family..."
                  value={herbSearch}
                  onChange={(e) => setHerbSearch(e.target.value)}
                  className="w-full pl-10 pr-3.5 py-2 text-xs sm:text-sm rounded-xl border border-[#A8CDB4]/65 dark:border-botanical-700 bg-white/80 dark:bg-botanical-950/70 text-[#193529] dark:text-white focus:outline-none focus:ring-2 focus:ring-[#329B68]/35"
                />
              </div>

              <div className="flex flex-wrap gap-1.5">
                {[
                  { id: 'all', label: `All (${herbs.length})` },
                  { id: 'model', label: 'Classifier Supported' },
                  { id: 'reference', label: 'Reference Profiles' },
                ].map((opt) => (
                  <button
                    key={opt.id}
                    type="button"
                    onClick={() => setHerbSupportFilter(opt.id)}
                    className={`px-3 py-1.5 rounded-xl text-xs font-semibold transition-all ${herbSupportFilter === opt.id
                      ? 'bg-gradient-to-r from-[#174C35] to-[#27834A] text-white'
                      : 'bg-[#EDF5EF] dark:bg-botanical-900 text-[#193529] dark:text-sage-200'
                      }`}
                  >
                    {opt.label}
                  </button>
                ))}
              </div>
            </div>

            <div className="flex items-center gap-1.5 text-[11px] text-[#718477] dark:text-sage-300">
              <Lock className="w-3.5 h-3.5 text-[#27834A]" />
              <span>Model class mappings &amp; support flags are locked.</span>
            </div>
          </Card>

          {catalogLoading ? (
            <LoadingSkeleton count={6} />
          ) : filteredHerbs.length === 0 ? (
            <EmptyState
              icon={BookOpen}
              title="No matching catalog records"
              description="Clear or adjust the catalog search filter."
              actionText="Reset Filter"
              onAction={() => {
                setHerbSearch('');
                setHerbSupportFilter('all');
              }}
            />
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {filteredHerbs.map((h) => (
                <Card key={h.id} hover className="p-4 flex flex-col justify-between space-y-3">
                  <div className="flex items-start gap-3">
                    <div className="w-14 h-14 rounded-xl overflow-hidden bg-[#EDF5EF] border border-[#A8CDB4]/50 flex-shrink-0">
                      <BotanicalImage commonName={h.common_name} className="w-full h-full" />
                    </div>
                    <div className="min-w-0 flex-1">
                      <div className="flex justify-between items-start gap-2">
                        <h4 className="font-bold text-[#193529] dark:text-white text-sm truncate">
                          {h.common_name}
                        </h4>
                        <Badge variant={h.is_model_supported ? 'primary' : 'secondary'} size="sm">
                          {h.is_model_supported ? `Class #${h.dimpsar_class_id}` : 'Reference'}
                        </Badge>
                      </div>
                      <p className="text-xs text-[#27834A] dark:text-[#A8CDB4] italic truncate">
                        {h.scientific_name}
                      </p>
                      <p className="text-[11px] text-[#718477] dark:text-sage-400 mt-0.5">
                        Family: {h.family}
                      </p>
                    </div>
                  </div>
                  <p className="text-xs text-[#718477] dark:text-sage-300 line-clamp-2">
                    {h.description || 'No description recorded.'}
                  </p>

                  <Button
                    size="sm"
                    variant="outline"
                    icon={Edit2}
                    onClick={() => {
                      setHerbToEdit(h);
                      setHerbEditForm({
                        description: h.description || '',
                        traditional_uses: h.traditional_uses || '',
                        preparation_methods: h.preparation_methods || '',
                        safety_precautions: h.safety_precautions || '',
                        contraindications: h.contraindications || '',
                        synonyms: h.synonyms || '',
                        attribution: h.attribution || '',
                      });
                    }}
                  >
                    Edit Metadata
                  </Button>
                </Card>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Tab 5: Activity & Monitoring */}
      {activeTab === 'activity' && (
        <div className="space-y-4">
          {activityLoading ? (
            <LoadingSkeleton count={5} />
          ) : activityItems.length === 0 ? (
            <EmptyState
              icon={Activity}
              title="No platform activity yet"
              description="User registrations, scans, and community submissions will appear here."
            />
          ) : (
            <Card className="overflow-hidden">
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs min-w-[600px]">
                  <thead className="bg-[#EDF5EF]/80 dark:bg-botanical-900/70 border-b border-[#174C35]/10 dark:border-botanical-800 text-[#718477] dark:text-sage-300 uppercase tracking-wider font-bold">
                    <tr>
                      <th className="px-4 py-3">Event</th>
                      <th className="px-4 py-3">Details</th>
                      <th className="px-4 py-3">Account</th>
                      <th className="px-4 py-3">Status</th>
                      <th className="px-4 py-3">Timestamp</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#174C35]/10 dark:divide-botanical-800/60">
                    {activityItems.map((ev, idx) => (
                      <tr key={`${ev.event_type}-${idx}`} className="hover:bg-[#EDF5EF]/40 dark:hover:bg-botanical-900/40">
                        <td className="px-4 py-3 font-bold text-[#193529] dark:text-white">{ev.title}</td>
                        <td className="px-4 py-3 text-[#718477] dark:text-sage-300">{ev.detail}</td>
                        <td className="px-4 py-3 text-[#718477] dark:text-sage-400">{ev.actor_email || '—'}</td>
                        <td className="px-4 py-3">
                          <Badge
                            variant={ev.status === 'pending' ? 'warning' : ev.status === 'deactivated' ? 'danger' : 'sage'}
                            size="sm"
                          >
                            {ev.status}
                          </Badge>
                        </td>
                        <td className="px-4 py-3 text-[#718477] dark:text-sage-400 whitespace-nowrap">
                          {new Date(ev.timestamp).toLocaleString()}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Card>
          )}
        </div>
      )}

      {/* Tab 6: AI, Model & System Status */}
      {activeTab === 'system' && (
        <div className="space-y-6">
          {systemLoading || !systemStatus ? (
            <LoadingSkeleton count={4} />
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              {/* Database & Storage */}
              <Card>
                <CardHeader>
                  <CardTitle className="text-base flex items-center gap-2">
                    <Database className="w-4 h-4 text-[#27834A]" />
                    <span>Database &amp; Record Counts</span>
                  </CardTitle>
                  <CardDescription>Live SQL connectivity and persisted entity counts.</CardDescription>
                </CardHeader>
                <CardContent className="space-y-3 text-xs">
                  <div className="flex items-center justify-between p-3 rounded-xl glass-tint-emerald">
                    <span className="font-semibold">Connection ({systemStatus.database.dialect})</span>
                    <Badge variant={systemStatus.database.connected ? 'sage' : 'danger'} size="sm">
                      {systemStatus.database.connected
                        ? `Connected (${systemStatus.database.latency_ms} ms)`
                        : 'Disconnected'}
                    </Badge>
                  </div>
                  <div className="grid grid-cols-2 gap-2.5">
                    {Object.entries(systemStatus.table_counts).map(([key, val]) => (
                      <div key={key} className="p-2.5 rounded-xl bg-white/70 dark:bg-botanical-900/50 border border-[#A8CDB4]/40 flex justify-between">
                        <span className="capitalize text-[#718477] dark:text-sage-300">{key.replace('_', ' ')}</span>
                        <span className="font-bold text-[#193529] dark:text-white">{val}</span>
                      </div>
                    ))}
                  </div>
                </CardContent>
              </Card>

              {/* Vision & AI Assistant */}
              <Card>
                <CardHeader>
                  <CardTitle className="text-base flex items-center gap-2">
                    <Cpu className="w-4 h-4 text-[#27834A]" />
                    <span>Vision Model &amp; AI Services</span>
                  </CardTitle>
                  <CardDescription>Runtime readiness for plant classification and botanical assistant.</CardDescription>
                </CardHeader>
                <CardContent className="space-y-3 text-xs">
                  <div className="p-3 rounded-xl bg-white/70 dark:bg-botanical-900/50 border border-[#A8CDB4]/40 space-y-1.5">
                    <div className="flex justify-between">
                      <span className="font-semibold">Identification Model</span>
                      <span className="font-mono font-bold">{systemStatus.identification_service.architecture}</span>
                    </div>
                    <div className="flex justify-between text-[#718477] dark:text-sage-300">
                      <span>Checkpoint File</span>
                      <Badge variant={systemStatus.identification_service.checkpoint_present ? 'sage' : 'danger'} size="sm">
                        {systemStatus.identification_service.checkpoint_present ? 'Present' : 'Missing'}
                      </Badge>
                    </div>
                    <div className="flex justify-between text-[#718477] dark:text-sage-300">
                      <span>Class Split</span>
                      <span>
                        {systemStatus.identification_service.supported_classes} Supported /{' '}
                        {systemStatus.identification_service.reference_species} Reference
                      </span>
                    </div>
                  </div>

                  <div className="p-3 rounded-xl bg-white/70 dark:bg-botanical-900/50 border border-[#A8CDB4]/40 space-y-1.5">
                    <div className="flex justify-between">
                      <span className="font-semibold">AI Assistant Engine</span>
                      <Badge variant="primary" size="sm">
                        Active: {systemStatus.assistant_service.active_provider}
                      </Badge>
                    </div>
                    <div className="flex justify-between text-[#718477] dark:text-sage-300">
                      <span>Google Gemini ({systemStatus.assistant_service.gemini_model || 'gemini'})</span>
                      <span>
                        {systemStatus.assistant_service.gemini_configured ? 'Free-Tier Ready' : 'Unavailable / Off'}
                      </span>
                    </div>
                    {systemStatus.assistant_service.gemini_quota && (
                      <div className="flex justify-between text-[#718477] dark:text-sage-300">
                        <span>Gemini Free Quota (RPD / RPM)</span>
                        <span className="font-mono">
                          {systemStatus.assistant_service.gemini_quota.requests_today}/
                          {systemStatus.assistant_service.gemini_quota.daily_limit} ·{' '}
                          {systemStatus.assistant_service.gemini_quota.rpm_used}/
                          {systemStatus.assistant_service.gemini_quota.rpm_limit} rpm
                        </span>
                      </div>
                    )}
                    <div className="flex justify-between text-[#718477] dark:text-sage-300">
                      <span>Local Ollama ({systemStatus.assistant_service.ollama_model})</span>
                      <span>{systemStatus.assistant_service.ollama_available ? 'Online' : 'Offline'}</span>
                    </div>
                    <div className="flex justify-between text-[#718477] dark:text-sage-300">
                      <span>Disease Vision Checkpoint</span>
                      <Badge variant={systemStatus.identification_service.disease_checkpoint_present ? 'sage' : 'warning'} size="sm">
                        {systemStatus.identification_service.disease_checkpoint_present ? 'Ready' : 'Missing'}
                      </Badge>
                    </div>
                    {systemStatus.assistant_service.rag_stats && (
                      <div className="flex justify-between text-[#718477] dark:text-sage-300">
                        <span>RAG Indexed Passages</span>
                        <span className="font-mono font-semibold">
                          {systemStatus.assistant_service.rag_stats.total_passages} total (
                          {systemStatus.assistant_service.rag_stats.approved} approved)
                        </span>
                      </div>
                    )}
                  </div>
                </CardContent>
              </Card>

              {/* Dataset Inventory */}
              <Card>
                <CardHeader>
                  <CardTitle className="text-base flex items-center gap-2">
                    <Layers className="w-4 h-4 text-[#27834A]" />
                    <span>Dataset &amp; Licensing Inventory</span>
                  </CardTitle>
                  <CardDescription>Licensed dataset separation from local training manifests.</CardDescription>
                </CardHeader>
                <CardContent className="space-y-2.5 text-xs">
                  {systemStatus.dataset_inventory.available ? (
                    <div className="grid grid-cols-3 gap-2.5 text-center">
                      <div className="p-3 rounded-xl glass-surface">
                        <p className="text-lg font-extrabold text-[#174C35] dark:text-white">
                          {systemStatus.dataset_inventory.unique_selected_images}
                        </p>
                        <p className="text-[11px] text-[#718477]">Total Images</p>
                      </div>
                      <div className="p-3 rounded-xl glass-tint-emerald">
                        <p className="text-lg font-extrabold text-[#27834A] dark:text-emerald-300">
                          {systemStatus.dataset_inventory.commercial_compatible_count}
                        </p>
                        <p className="text-[11px] text-[#718477]">Commercial</p>
                      </div>
                      <div className="p-3 rounded-xl glass-surface">
                        <p className="text-lg font-extrabold text-[#193529] dark:text-white">
                          {systemStatus.dataset_inventory.non_commercial_count}
                        </p>
                        <p className="text-[11px] text-[#718477]">Non-Commercial</p>
                      </div>
                    </div>
                  ) : (
                    <p className="text-xs text-[#718477]">
                      Local licensed dataset partition report is not present in this environment.
                    </p>
                  )}
                </CardContent>
              </Card>

              {/* Safe Runtime Settings */}
              <Card>
                <CardHeader>
                  <CardTitle className="text-base flex items-center gap-2">
                    <Shield className="w-4 h-4 text-[#27834A]" />
                    <span>Safe Security &amp; Runtime Parameters</span>
                  </CardTitle>
                  <CardDescription>Read-only operational settings (credentials omitted).</CardDescription>
                </CardHeader>
                <CardContent className="grid grid-cols-2 gap-2.5 text-xs">
                  {Object.entries(systemStatus.safe_settings).map(([k, v]) => (
                    <div key={k} className="p-2.5 rounded-xl bg-white/70 dark:bg-botanical-900/50 border border-[#A8CDB4]/40">
                      <span className="block text-[10px] uppercase tracking-wider text-[#718477] font-bold">
                        {k.replace(/_/g, ' ')}
                      </span>
                      <span className="font-semibold text-[#193529] dark:text-white truncate block mt-0.5">
                        {String(v)}
                      </span>
                    </div>
                  ))}
                </CardContent>
              </Card>

              {/* Background Model Training & Rollback */}
              <Card className="md:col-span-2">
                <CardHeader className="flex flex-row items-center justify-between flex-wrap gap-2">
                  <div>
                    <CardTitle className="text-base flex items-center gap-2">
                      <RefreshCw className="w-4 h-4 text-[#27834A]" />
                      <span>Safe Background Training &amp; Rollback</span>
                    </CardTitle>
                    <CardDescription>
                      Train candidate models in isolation without interrupting live inference. Rollback restores the prior checkpoint atomically.
                    </CardDescription>
                  </div>
                  <div className="flex items-center gap-2 flex-wrap text-xs">
                    <select
                      value={trainTarget}
                      onChange={(e) => setTrainTarget(e.target.value)}
                      className="px-2.5 py-1.5 rounded-xl border border-[#A8CDB4]/60 bg-white/80 dark:bg-botanical-900"
                    >
                      <option value="disease">Disease Classifier (8-Class CC0)</option>
                      <option value="herb">Herb Classifier (Commercial Splits)</option>
                    </select>
                    <input
                      type="number"
                      min={1}
                      max={25}
                      value={trainEpochs}
                      onChange={(e) => setTrainEpochs(e.target.value)}
                      className="w-16 px-2.5 py-1.5 rounded-xl border border-[#A8CDB4]/60 bg-white/80 dark:bg-botanical-900"
                      title="Training epochs"
                    />
                    <Button
                      size="sm"
                      loading={startingTraining}
                      disabled={Boolean(trainingStatus?.is_training)}
                      onClick={handleStartTraining}
                    >
                      {trainingStatus?.is_training ? 'Training Running...' : 'Start Background Training'}
                    </Button>
                  </div>
                </CardHeader>
                <CardContent className="space-y-4 text-xs">
                  {trainingStatus && (
                    <>
                      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                        {(['herb', 'disease']).map((tgt) => {
                          const info = trainingStatus.models?.[tgt] || {};
                          return (
                            <div key={tgt} className="p-3 rounded-xl glass-surface flex items-center justify-between gap-3">
                              <div>
                                <p className="font-bold uppercase text-[#174C35] dark:text-white">{tgt} Checkpoint</p>
                                <p className="text-[11px] font-mono text-[#718477]">
                                  SHA: {info.checkpoint_sha256_prefix || 'none'} · Backups: {info.backups_available || 0}
                                </p>
                              </div>
                              <Button
                                size="sm"
                                variant="outline"
                                disabled={!info.backups_available}
                                onClick={() => handleRollback(tgt)}
                              >
                                Rollback
                              </Button>
                            </div>
                          );
                        })}
                      </div>

                      {trainingStatus.jobs && trainingStatus.jobs.length > 0 ? (
                        <div className="space-y-2">
                          {trainingStatus.jobs.slice(0, 5).map((job) => (
                            <div key={job.job_id} className="p-3 rounded-xl bg-white/75 dark:bg-botanical-900/50 border border-[#A8CDB4]/40 flex flex-wrap items-center justify-between gap-2">
                              <div>
                                <span className="font-mono font-bold text-[#174C35] dark:text-white">{job.job_id}</span>
                                <span className="ml-2 uppercase text-[10px] font-semibold text-[#718477]">{job.target} · {job.epochs} ep</span>
                                {job.candidate_metrics && (
                                  <span className="ml-2 text-[11px] text-[#27834A] font-semibold">
                                    Test Acc: {(job.candidate_metrics.accuracy * 100).toFixed(1)}% · F1: {(job.candidate_metrics.macro_f1 * 100).toFixed(1)}%
                                  </span>
                                )}
                              </div>
                              <div className="flex items-center gap-2">
                                <Badge variant={job.status === 'validated' || job.status === 'promoted' ? 'sage' : job.status === 'failed' ? 'danger' : 'warning'} size="sm">
                                  {job.status}
                                </Badge>
                                {job.status === 'validated' && !job.promoted && (
                                  <Button size="sm" variant="primary" onClick={() => handlePromoteJob(job.job_id)}>
                                    Promote
                                  </Button>
                                )}
                              </div>
                            </div>
                          ))}
                        </div>
                      ) : (
                        <p className="text-[#718477]">No background training runs queued yet.</p>
                      )}
                    </>
                  )}
                </CardContent>
              </Card>

              {/* RAG Knowledge Enrichment & Admin Approval Queue */}
              <Card className="md:col-span-2">
                <CardHeader>
                  <CardTitle className="text-base flex items-center gap-2">
                    <BookOpen className="w-4 h-4 text-[#27834A]" />
                    <span>RAG Knowledge Enrichment &amp; Verification Queue</span>
                  </CardTitle>
                  <CardDescription>
                    Draft verified knowledge passages strictly from approved FloraCure sources and review before publishing into live RAG.
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-4 text-xs">
                  <form onSubmit={handleEnrichSubmit} className="grid grid-cols-1 sm:grid-cols-4 gap-2.5">
                    <select
                      value={enrichForm.source_type}
                      onChange={(e) => setEnrichForm({ ...enrichForm, source_type: e.target.value })}
                      className="px-3 py-2 rounded-xl border border-[#A8CDB4]/60 bg-white/80 dark:bg-botanical-900"
                    >
                      <option value="herb">FloraCure Herb Record</option>
                      <option value="pathology_topic">Plant Pathology Topic</option>
                      <option value="approved_document">Approved Document Text</option>
                    </select>
                    <input
                      type="text"
                      placeholder={enrichForm.source_type === 'herb' ? 'e.g. Tulsi' : enrichForm.source_type === 'pathology_topic' ? 'e.g. powdery-mildew' : 'Source ref ID'}
                      value={enrichForm.source_ref}
                      onChange={(e) => setEnrichForm({ ...enrichForm, source_ref: e.target.value })}
                      className="px-3 py-2 rounded-xl border border-[#A8CDB4]/60 bg-white/80 dark:bg-botanical-900"
                      required
                    />
                    <input
                      type="text"
                      placeholder="Optional Title"
                      value={enrichForm.title}
                      onChange={(e) => setEnrichForm({ ...enrichForm, title: e.target.value })}
                      className="px-3 py-2 rounded-xl border border-[#A8CDB4]/60 bg-white/80 dark:bg-botanical-900"
                    />
                    <Button type="submit" size="sm" loading={enriching}>
                      Draft Grounded Entry
                    </Button>
                    <textarea
                      rows={2}
                      placeholder="Optional curator note or required approved document text..."
                      value={enrichForm.raw_text}
                      onChange={(e) => setEnrichForm({ ...enrichForm, raw_text: e.target.value })}
                      className="sm:col-span-4 px-3 py-2 rounded-xl border border-[#A8CDB4]/60 bg-white/80 dark:bg-botanical-900"
                    />
                  </form>

                  <div className="space-y-2">
                    {candidates.length === 0 ? (
                      <p className="text-[#718477]">No enrichment drafts queued yet.</p>
                    ) : (
                      candidates.slice(0, 6).map((c) => (
                        <div key={c.id} className="p-3 rounded-xl bg-white/75 dark:bg-botanical-900/50 border border-[#A8CDB4]/40 space-y-2">
                          <div className="flex flex-wrap items-center justify-between gap-2">
                            <div>
                              <span className="font-bold text-[#174C35] dark:text-white">{c.title}</span>
                              <span className="ml-2 font-mono text-[10px] text-[#718477]">{c.id} · {c.provider_used} · overlap {(c.source_overlap_ratio * 100).toFixed(0)}%</span>
                            </div>
                            <Badge variant={c.status === 'approved' ? 'sage' : c.status === 'rejected' ? 'danger' : 'warning'} size="sm">
                              {c.status}
                            </Badge>
                          </div>
                          <p className="text-[#193529]/90 dark:text-sage-200 leading-relaxed">{c.proposed_passage}</p>
                          {c.status === 'pending' && (
                            <div className="flex gap-2">
                              <Button size="sm" variant="primary" onClick={() => handleReviewCandidate(c.id, 'approved')}>
                                Approve &amp; Publish to RAG
                              </Button>
                              <Button size="sm" variant="outline" onClick={() => handleReviewCandidate(c.id, 'rejected')}>
                                Reject
                              </Button>
                            </div>
                          )}
                        </div>
                      ))
                    )}
                  </div>
                </CardContent>
              </Card>
            </div>
          )}
        </div>
      )}

      {/* User Deactivate/Activate Confirmation */}
      <ConfirmationDialog
        isOpen={Boolean(userToToggle)}
        onClose={() => setUserToToggle(null)}
        onConfirm={handleToggleUser}
        title={userToToggle?.is_active ? 'Deactivate User Account?' : 'Reactivate User Account?'}
        message={`Are you sure you want to ${userToToggle?.is_active ? 'deactivate' : 'reactivate'} ${userToToggle?.email}?`}
        confirmText={userToToggle?.is_active ? 'Deactivate' : 'Reactivate'}
        danger={Boolean(userToToggle?.is_active)}
      />

      {/* Submission Review Decision Confirmation */}
      <ConfirmationDialog
        isOpen={reviewConfirmOpen}
        onClose={() => setReviewConfirmOpen(false)}
        onConfirm={handleConfirmedReviewSubmit}
        title={`Confirm Submission ${reviewAction === 'approved' ? 'Approval' : 'Rejection'}?`}
        message={`Mark "${selectedSub?.proposed_name || 'this submission'}" as ${reviewAction}?`}
        confirmText={reviewAction === 'approved' ? 'Confirm Approval' : 'Confirm Rejection'}
        danger={reviewAction === 'rejected'}
      />

      {/* Review Submission Modal */}
      {selectedSub && (
        <Modal isOpen={true} onClose={() => setSelectedSub(null)} title={`Review: ${selectedSub.proposed_name}`}>
          <form onSubmit={handleReviewFormSubmit} className="space-y-4">
            <div className="h-44 rounded-2xl bg-[#EDF5EF] overflow-hidden border border-[#A8CDB4]/50">
              <img src={resolveBackendAsset(selectedSub.image_path)} alt={selectedSub.proposed_name} className="w-full h-full object-cover" />
            </div>

            <div>
              <label className="block text-xs font-semibold text-[#193529] dark:text-sage-200 mb-1.5">
                Decision
              </label>
              <div className="grid grid-cols-2 gap-3">
                <button
                  type="button"
                  onClick={() => setReviewAction('approved')}
                  className={`py-2.5 px-3 rounded-xl text-xs font-bold border flex items-center justify-center space-x-1.5 transition ${reviewAction === 'approved'
                    ? 'bg-[#EDF5EF] border-[#27834A] text-[#174C35]'
                    : 'glass-surface text-[#718477]'
                    }`}
                >
                  <CheckCircle className="w-4 h-4 text-[#27834A]" />
                  <span>Approve</span>
                </button>
                <button
                  type="button"
                  onClick={() => setReviewAction('rejected')}
                  className={`py-2.5 px-3 rounded-xl text-xs font-bold border flex items-center justify-center space-x-1.5 transition ${reviewAction === 'rejected'
                    ? 'bg-rose-50 border-rose-500 text-rose-800'
                    : 'glass-surface text-[#718477]'
                    }`}
                >
                  <XCircle className="w-4 h-4 text-rose-600" />
                  <span>Reject</span>
                </button>
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold text-[#193529] dark:text-sage-200 mb-1.5">
                Review Feedback (Optional)
              </label>
              <textarea
                rows={3}
                placeholder="Notes for the contributor..."
                value={reviewFeedback}
                onChange={(e) => setReviewFeedback(e.target.value)}
                className="w-full text-xs py-2.5 px-3 rounded-xl border border-[#A8CDB4]/70 bg-white/80 dark:bg-botanical-950/70"
              />
            </div>

            <div className="flex justify-end space-x-2 pt-2">
              <Button variant="outline" type="button" onClick={() => setSelectedSub(null)}>
                Cancel
              </Button>
              <Button type="submit" loading={submittingReview}>
                Submit Decision
              </Button>
            </div>
          </form>
        </Modal>
      )}

      {/* Edit Herb Metadata Modal */}
      {herbToEdit && (
        <Modal isOpen={true} onClose={() => setHerbToEdit(null)} title={`Edit Metadata: ${herbToEdit.common_name}`} maxWidth="max-w-lg">
          <form onSubmit={handleHerbEditSubmit} className="space-y-3">
            <div>
              <label className="block text-xs font-semibold text-[#193529] dark:text-sage-200 mb-1">
                Description
              </label>
              <textarea
                rows={3}
                value={herbEditForm.description}
                onChange={(e) => setHerbEditForm({ ...herbEditForm, description: e.target.value })}
                className="w-full text-xs py-2 px-3 rounded-xl border border-[#A8CDB4]/70 bg-white/80 dark:bg-botanical-950/70"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-[#193529] dark:text-sage-200 mb-1">
                Traditional Uses
              </label>
              <textarea
                rows={2}
                value={herbEditForm.traditional_uses}
                onChange={(e) => setHerbEditForm({ ...herbEditForm, traditional_uses: e.target.value })}
                className="w-full text-xs py-2 px-3 rounded-xl border border-[#A8CDB4]/70 bg-white/80 dark:bg-botanical-950/70"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-[#193529] dark:text-sage-200 mb-1">
                Preparation Methods
              </label>
              <textarea
                rows={2}
                value={herbEditForm.preparation_methods}
                onChange={(e) => setHerbEditForm({ ...herbEditForm, preparation_methods: e.target.value })}
                className="w-full text-xs py-2 px-3 rounded-xl border border-[#A8CDB4]/70 bg-white/80 dark:bg-botanical-950/70"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-[#193529] dark:text-sage-200 mb-1">
                Safety Precautions
              </label>
              <textarea
                rows={2}
                value={herbEditForm.safety_precautions}
                onChange={(e) => setHerbEditForm({ ...herbEditForm, safety_precautions: e.target.value })}
                className="w-full text-xs py-2 px-3 rounded-xl border border-[#A8CDB4]/70 bg-white/80 dark:bg-botanical-950/70"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-[#193529] dark:text-sage-200 mb-1">
                Contraindications
              </label>
              <textarea
                rows={2}
                value={herbEditForm.contraindications}
                onChange={(e) => setHerbEditForm({ ...herbEditForm, contraindications: e.target.value })}
                className="w-full text-xs py-2 px-3 rounded-xl border border-[#A8CDB4]/70 bg-white/80 dark:bg-botanical-950/70"
              />
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-semibold text-[#193529] dark:text-sage-200 mb-1">
                  Synonyms
                </label>
                <input
                  type="text"
                  value={herbEditForm.synonyms}
                  onChange={(e) => setHerbEditForm({ ...herbEditForm, synonyms: e.target.value })}
                  className="w-full text-xs py-2 px-3 rounded-xl border border-[#A8CDB4]/70 bg-white/80 dark:bg-botanical-950/70"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-[#193529] dark:text-sage-200 mb-1">
                  Attribution
                </label>
                <input
                  type="text"
                  value={herbEditForm.attribution}
                  onChange={(e) => setHerbEditForm({ ...herbEditForm, attribution: e.target.value })}
                  className="w-full text-xs py-2 px-3 rounded-xl border border-[#A8CDB4]/70 bg-white/80 dark:bg-botanical-950/70"
                />
              </div>
            </div>
            <div className="flex justify-end space-x-2 pt-2">
              <Button variant="outline" type="button" onClick={() => setHerbToEdit(null)}>
                Cancel
              </Button>
              <Button type="submit" loading={savingHerb}>
                Save Botanical Metadata
              </Button>
            </div>
          </form>
        </Modal>
      )}
    </div>
  );
}
