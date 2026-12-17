import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  ScanLine,
  BookOpen,
  Sparkles,
  Stethoscope,
  History,
  ShieldAlert,
  ArrowRight,
  ArrowUpRight,
  CheckCircle2,
  Server,
  Sprout,
  Clock,
  Droplets,
  Calendar,
  LogIn,
} from 'lucide-react';
import { Button } from '../components/ui/Button';
import { Card, CardHeader, CardTitle, CardDescription, CardContent, StatCard } from '../components/ui/Card';
import { Badge } from '../components/ui/Badge';
import { EmptyState } from '../components/ui/EmptyState';
import BotanicalImage, { resolveHerbDisplayPhoto } from '../components/ui/BotanicalImage';
import HerbDrawer from '../components/herbs/HerbDrawer';
import { useApp } from '../context/AppContext';
import { useAuth } from '../context/AuthContext';
import { getHerbs, getHerbById } from '../services/herbs';
import { getScanHistory } from '../services/identification';
import { getGardenStats, getGardenReminders } from '../services/garden';
import { resolveBackendAsset } from '../services/apiBase';

const QUICK_AI_TOPICS = [
  'How do I prevent fungal leaf spot on Tulsi?',
  'Compare Aloe Vera and Amla botanical traits',
  'What causes root rot in potted medicinal herbs?',
];

export default function DashboardPage() {
  const navigate = useNavigate();
  const { backendStatus } = useApp();
  const { user, isAuthenticated } = useAuth();

  const [catalogTotal, setCatalogTotal] = useState(null);
  const [spotlightHerbs, setSpotlightHerbs] = useState([]);
  const [recentScans, setRecentScans] = useState([]);
  const [totalScans, setTotalScans] = useState(null);
  const [gardenStats, setGardenStats] = useState(null);
  const [reminders, setReminders] = useState([]);
  const [loadingActivity, setLoadingActivity] = useState(false);

  const [drawerHerb, setDrawerHerb] = useState(null);
  const [drawerOpen, setDrawerOpen] = useState(false);

  useEffect(() => {
    getHerbs({ page: 1, pageSize: 12, isModelSupported: true })
      .then((data) => {
        if (data?.items?.length > 0) {
          const offset = new Date().getDate() % data.items.length;
          const ordered = [...data.items.slice(offset), ...data.items.slice(0, offset)];
          setSpotlightHerbs(ordered.slice(0, 4));
        }
      })
      .catch(() => {});

    getHerbs({ page: 1, pageSize: 1 })
      .then((data) => {
        if (typeof data?.total === 'number') setCatalogTotal(data.total);
      })
      .catch(() => {});
  }, []);

  useEffect(() => {
    if (!isAuthenticated) {
      setRecentScans([]);
      setTotalScans(null);
      setGardenStats(null);
      setReminders([]);
      return;
    }

    let cancelled = false;
    setLoadingActivity(true);

    Promise.all([
      getScanHistory({ page: 1, pageSize: 3 }).catch(() => ({ items: [], total: 0 })),
      getGardenStats().catch(() => null),
      getGardenReminders().catch(() => []),
    ])
      .then(([scanData, gStats, gReminders]) => {
        if (cancelled) return;
        setRecentScans(scanData.items || []);
        setTotalScans(scanData.total ?? 0);
        setGardenStats(gStats);
        setReminders(Array.isArray(gReminders) ? gReminders.slice(0, 4) : []);
      })
      .finally(() => {
        if (!cancelled) setLoadingActivity(false);
      });

    return () => {
      cancelled = true;
    };
  }, [isAuthenticated]);

  const handleOpenHerbDrawer = async (herbOrId) => {
    if (!herbOrId) return;
    if (typeof herbOrId === 'object') {
      setDrawerHerb(herbOrId);
      setDrawerOpen(true);
      return;
    }
    try {
      const h = await getHerbById(herbOrId);
      setDrawerHerb(h);
      setDrawerOpen(true);
    } catch {
      // ignore
    }
  };

  const MODULE_SHORTCUTS = [
    {
      title: 'Plant Identification',
      description: 'Classify medicinal plants from leaf photos using MobileNetV3 vision.',
      icon: ScanLine,
      path: '/identify',
      tag: '40-Class CV',
      tagVariant: 'primary',
    },
    {
      title: 'Botanical Library',
      description: 'Search 60 medicinal herbs with verified taxonomy & safety monographs.',
      icon: BookOpen,
      path: '/herbs',
      tag: '60 Species',
      tagVariant: 'botanical',
    },
    {
      title: 'Personal Herb Garden',
      description: 'Maintain your collection, log care activities, and monitor reminders.',
      icon: Sprout,
      path: '/garden',
      tag: 'Garden Care',
      tagVariant: 'sage',
    },
    {
      title: 'Disease Guidance',
      description: 'Diagnose plant symptoms like mildew, leaf spot, and root rot safely.',
      icon: Stethoscope,
      path: '/disease-guidance',
      tag: 'Plant Health',
      tagVariant: 'warning',
    },
  ];

  const greetingName = isAuthenticated && user?.full_name ? user.full_name.split(' ')[0] : null;
  const leadHerb = spotlightHerbs[0] || null;
  const leadPhoto = resolveHerbDisplayPhoto(leadHerb);

  return (
    <div className="space-y-7 max-w-7xl mx-auto">
      {/* 1. Botanical Glass Hero + Xilion-inspired Specimen Showcase */}
      <section className="relative overflow-hidden rounded-3xl shadow-elevated border border-white/45 dark:border-botanical-800/60 bg-[#174C35] text-white">
        <div className="absolute inset-0">
          <img
            src="/herbs/tulsi.jpg"
            alt="Medicinal Tulsi foliage background"
            className="w-full h-full object-cover object-center opacity-40 scale-105"
          />
          <div className="absolute inset-0 bg-gradient-to-r from-[#0D2B1E]/95 via-[#174C35]/88 to-[#27834A]/65" />
          <div className="absolute -right-24 -top-24 w-96 h-96 rounded-full bg-[#329B68]/25 blur-3xl pointer-events-none" />
        </div>

        <div className="relative z-10 grid grid-cols-1 lg:grid-cols-12 gap-6 p-6 sm:p-9 lg:p-10 items-center">
          <div className="lg:col-span-7 space-y-5">
            <div className="inline-flex items-center space-x-2 px-3.5 py-1.5 rounded-full bg-white/12 backdrop-blur-md text-[#EDF5EF] text-xs font-semibold border border-white/25">
              <Sprout className="w-3.5 h-3.5 text-[#A8CDB4]" />
              <span>
                {greetingName ? `Welcome back, ${greetingName}` : 'FloraCure Botanical Intelligence Platform'}
              </span>
            </div>

            <h1 className="text-3xl sm:text-4xl lg:text-5xl font-extrabold tracking-tight text-white leading-[1.12]">
              Smart Plant Care, Species Identification &amp; Herb Health
            </h1>

            <p className="text-[#EDF5EF]/90 text-sm sm:text-base leading-relaxed max-w-2xl">
              Identify medicinal plants with deep learning vision, track personal garden care schedules, prevent plant diseases, and consult your botanical assistant.
            </p>

            <div className="flex flex-wrap items-center gap-3 pt-1">
              <Button
                size="lg"
                variant="secondary"
                icon={ScanLine}
                onClick={() => navigate('/identify')}
                className="shadow-glow-emerald rounded-full"
              >
                Identify a Plant
              </Button>
              <Button
                size="lg"
                variant="hero-glass"
                icon={BookOpen}
                onClick={() => navigate('/herbs')}
                className="rounded-full"
              >
                Explore Herb Library
              </Button>
              <Button
                size="lg"
                variant="hero-glass"
                icon={Sparkles}
                onClick={() => navigate('/assistant')}
                className="rounded-full"
              >
                AI Assistant
              </Button>
            </div>
          </div>

          {/* Right Nested Glass Specimen Panel (Ref 1 & Ref 2 inspired) */}
          <div className="lg:col-span-5 space-y-3">
            {leadHerb && (
              <div
                onClick={() => handleOpenHerbDrawer(leadHerb)}
                className="rounded-2xl bg-white/12 backdrop-blur-xl border border-white/25 p-4 hover:bg-white/18 transition-all duration-300 cursor-pointer group shadow-glass"
              >
                <div className="flex items-center justify-between mb-3">
                  <span className="text-[11px] uppercase tracking-wider font-bold text-[#A8CDB4]">
                    Featured Botanical Specimen
                  </span>
                  <span className="w-7 h-7 rounded-full bg-[#329B68] text-white flex items-center justify-center shadow-sm group-hover:scale-105 transition-transform">
                    <ArrowUpRight className="w-4 h-4" />
                  </span>
                </div>
                <div className="flex items-center gap-3.5">
                  <div className="w-16 h-16 rounded-2xl overflow-hidden border border-white/30 flex-shrink-0 bg-[#0D2B1E]">
                    <BotanicalImage
                      src={leadPhoto?.url}
                      commonName={leadHerb.common_name}
                      scientificName={leadHerb.scientific_name}
                      className="w-full h-full"
                      imgClassName="w-full h-full object-cover group-hover:scale-105 transition-transform duration-300"
                    />
                  </div>
                  <div className="min-w-0 flex-1">
                    <h2 className="font-serif font-bold text-lg text-white truncate">
                      {leadHerb.common_name}
                    </h2>
                    <p className="text-xs italic text-[#A8CDB4] truncate">
                      {leadHerb.scientific_name}
                    </p>
                    <p className="text-[11px] text-white/75 mt-1 truncate">
                      Family: {leadHerb.family || 'Verified Botanical'}
                    </p>
                  </div>
                </div>
              </div>
            )}

            {/* 2x2 Compact Glass Capability Pills (Ref 1 inspired, grounded in real app capabilities) */}
            <div className="grid grid-cols-2 gap-2.5 text-xs">
              <button
                type="button"
                onClick={() => navigate('/identify')}
                className="p-3 rounded-2xl bg-white/10 hover:bg-white/18 backdrop-blur-md border border-white/20 text-left transition-colors"
              >
                <span className="text-[10px] uppercase tracking-wider text-[#A8CDB4] font-bold block">
                  Vision Model
                </span>
                <span className="font-bold text-white mt-0.5 block">40 DIMPSAR Classes</span>
              </button>
              <button
                type="button"
                onClick={() => navigate('/herbs')}
                className="p-3 rounded-2xl bg-white/10 hover:bg-white/18 backdrop-blur-md border border-white/20 text-left transition-colors"
              >
                <span className="text-[10px] uppercase tracking-wider text-[#A8CDB4] font-bold block">
                  Taxonomic DB
                </span>
                <span className="font-bold text-white mt-0.5 block">60 Curated Herbs</span>
              </button>
            </div>
          </div>
        </div>
      </section>

      {/* 2. Live Botanical Statistics Row (Actual Backend Data Only) */}
      <section aria-label="Platform statistics" className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          icon={BookOpen}
          label="Herb Catalog Species"
          value={catalogTotal !== null ? catalogTotal : '60'}
          hint="40 Vision + 20 Reference"
          tone="emerald"
        />
        <StatCard
          icon={ScanLine}
          label={isAuthenticated ? 'Your Plant Scans' : 'Vision Classifier'}
          value={isAuthenticated ? (totalScans !== null ? totalScans : '—') : '40 Classes'}
          hint={isAuthenticated ? 'Saved to scan history' : 'MobileNetV3-Small ready'}
          tone="forest"
        />
        <StatCard
          icon={Sprout}
          label={isAuthenticated ? 'My Garden Plants' : 'Garden Tracker'}
          value={isAuthenticated ? (gardenStats ? gardenStats.total_plants : '—') : 'Private'}
          hint={
            isAuthenticated
              ? gardenStats
                ? `${gardenStats.total_species} unique species`
                : 'Personal herb collection'
              : 'Sign in to track plants'
          }
          tone="emerald"
        />
        <StatCard
          icon={Clock}
          label={isAuthenticated ? 'Care Reminders' : 'API Gateway'}
          value={isAuthenticated ? reminders.length : backendStatus.connected ? 'Online' : 'Offline'}
          hint={
            isAuthenticated
              ? gardenStats?.overdue_tasks_count > 0
                ? `${gardenStats.overdue_tasks_count} overdue task(s)`
                : 'All schedules monitored'
              : backendStatus.data?.database?.latency_ms !== undefined
              ? `${backendStatus.data.database.latency_ms} ms DB ping`
              : 'Health check active'
          }
          tone={gardenStats?.overdue_tasks_count > 0 ? 'amber' : 'sky'}
        />
      </section>

      {/* 3. Species Spotlight Photo Strip (Ref 2 + Ref 3 inspired) */}
      {spotlightHerbs.length > 0 && (
        <section>
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-lg font-extrabold text-[#174C35] dark:text-white tracking-tight">
                Botanical Species Spotlight
              </h2>
              <p className="text-xs text-[#718477] dark:text-sage-300">
                Verified medicinal plants from the FloraCure catalog
              </p>
            </div>
            <Button variant="ghost" size="sm" onClick={() => navigate('/herbs')} icon={ArrowRight} iconPosition="right">
              Browse all 60
            </Button>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {spotlightHerbs.map((herb, idx) => {
              const photo = resolveHerbDisplayPhoto(herb);
              return (
                <Card
                  key={herb.id}
                  hover
                  onClick={() => handleOpenHerbDrawer(herb)}
                  className={`overflow-hidden cursor-pointer group ${
                    idx === 0 ? 'ring-2 ring-[#329B68]/45' : ''
                  }`}
                >
                  <div className="relative h-48 bg-[#EDF5EF] dark:bg-botanical-900 overflow-hidden">
                    <BotanicalImage
                      src={photo?.url}
                      commonName={herb.common_name}
                      scientificName={herb.scientific_name}
                      className="w-full h-full"
                      imgClassName="w-full h-full object-cover group-hover:scale-105 transition-transform duration-500"
                    />
                    <div className="absolute inset-0 bg-gradient-to-t from-[#0D2B1E]/85 via-[#0D2B1E]/20 to-transparent" />

                    <div className="absolute top-3 left-3">
                      <span className="text-[10px] font-bold uppercase tracking-wider px-2.5 py-1 rounded-full bg-white/85 text-[#174C35] backdrop-blur-md">
                        {herb.family || 'Medicinal'}
                      </span>
                    </div>

                    {/* Bottom Frosted Overlay Strip (Ref 3 inspired) */}
                    <div className="absolute inset-x-2.5 bottom-2.5 rounded-xl bg-white/18 backdrop-blur-md border border-white/25 px-3 py-2 flex items-center justify-between gap-2 text-white">
                      <div className="min-w-0">
                        <h3 className="font-serif font-bold text-sm truncate">{herb.common_name}</h3>
                        <p className="text-[11px] italic text-[#EDF5EF]/85 truncate">{herb.scientific_name}</p>
                      </div>
                      <span className="w-7 h-7 rounded-full bg-[#329B68] text-white flex items-center justify-center flex-shrink-0 group-hover:bg-[#27834A] transition-colors">
                        <ArrowUpRight className="w-3.5 h-3.5" />
                      </span>
                    </div>
                  </div>
                </Card>
              );
            })}
          </div>
        </section>
      )}

      {/* 4. Primary Workspace Shortcuts */}
      <section>
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-extrabold text-[#174C35] dark:text-white tracking-tight">
            Botanical Workspaces
          </h2>
          <span className="text-xs font-medium text-[#718477] dark:text-sage-300">Quick Navigation</span>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {MODULE_SHORTCUTS.map((mod) => {
            const Icon = mod.icon;
            return (
              <Card
                key={mod.title}
                hover
                onClick={() => navigate(mod.path)}
                className="p-5 cursor-pointer group flex flex-col justify-between"
              >
                <div>
                  <div className="flex items-center justify-between mb-3.5">
                    <div className="w-11 h-11 rounded-2xl bg-[#EDF5EF] dark:bg-botanical-900/80 text-[#27834A] dark:text-[#A8CDB4] border border-[#A8CDB4]/50 dark:border-botanical-700/60 flex items-center justify-center group-hover:bg-gradient-to-br group-hover:from-[#174C35] group-hover:to-[#27834A] group-hover:text-white transition-all duration-200 shadow-subtle">
                      <Icon className="w-5 h-5" />
                    </div>
                    <Badge variant={mod.tagVariant} size="sm">
                      {mod.tag}
                    </Badge>
                  </div>
                  <h3 className="font-bold text-[#193529] dark:text-white group-hover:text-[#27834A] dark:group-hover:text-[#A8CDB4] text-sm mb-1.5 transition-colors">
                    {mod.title}
                  </h3>
                  <p className="text-xs text-[#718477] dark:text-sage-300 leading-relaxed">{mod.description}</p>
                </div>
                <div className="mt-4 pt-3 border-t border-[#174C35]/10 dark:border-botanical-800/60 flex items-center text-xs font-semibold text-[#27834A] dark:text-[#A8CDB4]">
                  <span>Open workspace</span>
                  <ArrowRight className="w-3.5 h-3.5 ml-1.5 transition-transform group-hover:translate-x-1" />
                </div>
              </Card>
            );
          })}
        </div>
      </section>

      {/* 5. Two-Column Row: Recently Identified Plants + AI Assistant Prompts & Garden Reminders */}
      <section className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Left Column: Recent Plant Scans (7 cols) */}
        <div className="lg:col-span-7">
          <Card className="h-full flex flex-col">
            <CardHeader className="flex flex-row items-center justify-between pb-3 border-b border-[#174C35]/10 dark:border-botanical-800/60">
              <div>
                <CardTitle>Recently Identified Plants</CardTitle>
                <CardDescription>
                  Authentic predictions and confidence scores from your account history.
                </CardDescription>
              </div>
              {isAuthenticated && (
                <Button variant="ghost" size="sm" icon={History} onClick={() => navigate('/history')}>
                  View All
                </Button>
              )}
            </CardHeader>

            <CardContent className="flex-1 flex flex-col justify-center py-5">
              {!isAuthenticated ? (
                <EmptyState
                  icon={LogIn}
                  title="Sign In for Personal History"
                  description="Sign in to save leaf identifications, monitor your herb garden care schedules, and access the AI Botanical Assistant."
                  action={
                    <div className="flex flex-wrap justify-center gap-2.5">
                      <Button size="sm" onClick={() => navigate('/login')}>
                        Sign In
                      </Button>
                      <Button size="sm" variant="outline" onClick={() => navigate('/identify')}>
                        Try Plant Identifier
                      </Button>
                    </div>
                  }
                />
              ) : loadingActivity ? (
                <div className="space-y-3">
                  {[1, 2, 3].map((n) => (
                    <div key={n} className="h-16 rounded-xl bg-[#EDF5EF]/70 dark:bg-botanical-900/50 animate-pulse" />
                  ))}
                </div>
              ) : recentScans.length === 0 ? (
                <EmptyState
                  icon={ScanLine}
                  title="No Scan History Yet"
                  description="Upload a photo of a medicinal leaf or plant to generate your first identification result with confidence scores."
                  actionText="Identify Plant Now"
                  onAction={() => navigate('/identify')}
                />
              ) : (
                <div className="space-y-3">
                  {recentScans.map((scan) => (
                    <div
                      key={scan.id}
                      onClick={() => scan.matched_herb_id && handleOpenHerbDrawer(scan.matched_herb_id)}
                      className={`p-3.5 rounded-2xl border border-[#A8CDB4]/45 dark:border-botanical-800 bg-white/60 dark:bg-botanical-900/45 flex items-center justify-between gap-4 transition-all ${
                        scan.matched_herb_id
                          ? 'hover:border-[#329B68] hover:bg-white/90 dark:hover:bg-botanical-900/75 cursor-pointer'
                          : ''
                      }`}
                    >
                      <div className="flex items-center gap-3.5 min-w-0">
                        <div className="w-14 h-14 rounded-xl overflow-hidden bg-[#EDF5EF] border border-[#A8CDB4]/50 flex-shrink-0">
                          <BotanicalImage
                            src={resolveBackendAsset(scan.thumbnail_path || scan.image_path)}
                            commonName={scan.predicted_label}
                            alt={scan.predicted_label}
                            className="w-full h-full"
                          />
                        </div>
                        <div className="min-w-0">
                          <div className="flex items-center gap-2 flex-wrap">
                            <h4 className="font-bold text-[#193529] dark:text-white text-sm truncate">
                              {scan.predicted_label}
                            </h4>
                            <Badge variant="sage" size="sm">
                              {(scan.confidence * 100).toFixed(1)}% match
                            </Badge>
                          </div>
                          {scan.scientific_name && (
                            <p className="text-xs italic font-serif text-[#27834A] dark:text-[#A8CDB4] truncate">
                              {scan.scientific_name}
                            </p>
                          )}
                          <p className="text-[11px] text-[#718477] dark:text-sage-400 mt-0.5">
                            {new Date(scan.created_at).toLocaleDateString(undefined, {
                              month: 'short',
                              day: 'numeric',
                              year: 'numeric',
                            })}
                          </p>
                        </div>
                      </div>
                      {scan.matched_herb_id && <ArrowUpRight className="w-4 h-4 text-[#27834A] flex-shrink-0" />}
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>
        </div>

        {/* Right Column: AI Botanical Assistant Quick Prompts + Garden Care Reminders / Standards (5 cols) */}
        <div className="lg:col-span-5 space-y-6">
          {isAuthenticated && reminders.length > 0 && (
            <Card variant="emerald">
              <CardHeader className="pb-2 flex flex-row items-center justify-between">
                <CardTitle className="text-base flex items-center gap-2">
                  <Droplets className="w-4 h-4 text-[#27834A]" />
                  <span>Garden Care Reminders</span>
                </CardTitle>
                <Button size="sm" variant="ghost" onClick={() => navigate('/garden')}>
                  Open Garden
                </Button>
              </CardHeader>
              <CardContent className="space-y-2.5 pt-1">
                {reminders.map((rem) => (
                  <div
                    key={rem.schedule_id}
                    onClick={() => navigate('/garden')}
                    className="p-3 rounded-xl bg-white/80 dark:bg-botanical-950/70 border border-[#A8CDB4]/50 dark:border-botanical-800 flex items-center justify-between gap-2 cursor-pointer hover:border-[#329B68] transition-colors"
                  >
                    <div className="min-w-0">
                      <p className="text-xs font-bold text-[#193529] dark:text-white truncate">
                        {rem.plant_nickname || rem.herb_common_name}
                      </p>
                      <p className="text-[11px] text-[#718477] dark:text-sage-300 capitalize">
                        {rem.activity_type} •{' '}
                        <span className={rem.is_overdue ? 'text-rose-600 font-semibold' : 'text-[#27834A] font-medium'}>
                          {rem.is_overdue ? 'Overdue' : 'Scheduled'} (
                          {new Date(rem.next_due_date).toLocaleDateString(undefined, { month: 'short', day: 'numeric' })}
                          )
                        </span>
                      </p>
                    </div>
                    <Calendar className="w-4 h-4 text-[#27834A] flex-shrink-0" />
                  </div>
                ))}
              </CardContent>
            </Card>
          )}

          {/* Ref 2-inspired AI Botanical Assistant Quick Prompts Card */}
          <Card>
            <CardHeader className="pb-3 border-b border-[#174C35]/10 dark:border-botanical-800/60 flex flex-row items-center justify-between">
              <div>
                <div className="flex items-center space-x-2">
                  <Sparkles className="w-4 h-4 text-[#27834A]" />
                  <span className="text-xs uppercase font-bold tracking-wider text-[#27834A] dark:text-[#A8CDB4]">
                    AI Botanical Agent
                  </span>
                </div>
                <CardTitle className="text-base mt-1">Quick Plant Care Consultations</CardTitle>
              </div>
              <button
                onClick={() => navigate('/assistant')}
                aria-label="Open AI Botanical Assistant"
                className="w-8 h-8 rounded-full bg-[#EDF5EF] dark:bg-botanical-900 text-[#27834A] flex items-center justify-center hover:bg-[#DCECE0] transition-colors"
              >
                <ArrowUpRight className="w-4 h-4" />
              </button>
            </CardHeader>
            <CardContent className="space-y-2.5 pt-4">
              {QUICK_AI_TOPICS.map((prompt) => (
                <button
                  key={prompt}
                  onClick={() => navigate('/assistant')}
                  className="w-full p-3 rounded-xl bg-[#EDF5EF]/75 dark:bg-botanical-900/55 hover:bg-[#DCECE0]/90 dark:hover:bg-botanical-900 border border-[#A8CDB4]/45 dark:border-botanical-800 text-left text-xs font-medium text-[#193529] dark:text-sage-100 flex items-center justify-between gap-2 transition-colors group"
                >
                  <span className="truncate">{prompt}</span>
                  <ArrowUpRight className="w-3.5 h-3.5 text-[#27834A] flex-shrink-0 group-hover:translate-x-0.5 transition-transform" />
                </button>
              ))}

              <div className="pt-2 text-[11px] text-[#718477] dark:text-sage-400 flex items-start gap-2">
                <ShieldAlert className="w-3.5 h-3.5 text-[#27834A] flex-shrink-0 mt-0.5" />
                <span>
                  FloraCure addresses plant health and botanical taxonomy — not human medical diagnosis.
                </span>
              </div>
            </CardContent>
          </Card>
        </div>
      </section>

      {/* 6. Infrastructure & Platform Health Status Bar */}
      <Card className="p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3 text-xs">
        <div className="flex items-center space-x-3">
          <div
            className={`p-2 rounded-xl ${
              backendStatus.connected
                ? 'bg-[#EDF5EF] dark:bg-botanical-900 text-[#27834A] dark:text-emerald-300'
                : 'bg-rose-50 text-rose-700'
            }`}
          >
            <Server className="w-4 h-4" />
          </div>
          <div className="text-[#718477] dark:text-sage-300">
            <span className="font-bold text-[#193529] dark:text-white">Platform Gateway:</span>{' '}
            <span>{backendStatus.data?.app || 'FloraCure Botanical Intelligence API v2.1'}</span>
            <span className="mx-2 opacity-40">|</span>
            <span>
              Database:{' '}
              <strong className="text-[#193529] dark:text-white">
                {backendStatus.data?.database?.dialect || 'SQLite'}
              </strong>
            </span>
          </div>
        </div>

        <div className="flex items-center space-x-2.5">
          <span className="text-[#718477] dark:text-sage-400">Latency:</span>
          <span className="font-mono font-bold text-[#174C35] dark:text-[#A8CDB4]">
            {backendStatus.data?.database?.latency_ms !== undefined
              ? `${backendStatus.data.database.latency_ms} ms`
              : 'N/A'}
          </span>
          <Badge variant={backendStatus.connected ? 'sage' : 'danger'} size="sm">
            {backendStatus.connected ? 'System Healthy' : 'Service Offline'}
          </Badge>
        </div>
      </Card>

      <HerbDrawer
        herb={drawerHerb}
        isOpen={drawerOpen}
        onClose={() => setDrawerOpen(false)}
      />
    </div>
  );
}
