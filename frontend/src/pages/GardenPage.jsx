import React, { useState, useEffect } from 'react';
import {
  Sprout,
  Plus,
  Search,
  Filter,
  Calendar,
  Clock,
  Droplets,
  Scissors,
  Layers,
  Sparkles,
  AlertTriangle,
  CheckCircle2,
  Trash2,
  Edit2,
  Camera,
  MapPin,
  ExternalLink,
  ArrowUpRight,
} from 'lucide-react';
import PageHeader from '../components/ui/PageHeader';
import Button from '../components/ui/Button';
import Card, { CardHeader, CardTitle, CardContent, StatCard } from '../components/ui/Card';
import Badge from '../components/ui/Badge';
import EmptyState from '../components/ui/EmptyState';
import LoadingSkeleton from '../components/ui/LoadingSkeleton';
import Input from '../components/ui/Input';
import Modal, { ConfirmationDialog } from '../components/ui/Modal';
import BotanicalImage from '../components/ui/BotanicalImage';
import HerbDrawer from '../components/herbs/HerbDrawer';
import { resolveBackendAsset } from '../services/apiBase';
import {
  getGardenStats,
  getGardenReminders,
  getGardenPlants,
  addGardenPlant,
  getGardenPlantById,
  updateGardenPlant,
  deleteGardenPlant,
  uploadPlantPhoto,
  addPlantCareLog,
  deletePlantCareLog,
  addPlantSchedule,
  deletePlantSchedule,
  completeScheduleTask,
} from '../services/garden';
import { getHerbs, getHerbById } from '../services/herbs';

const ACTIVITY_ICONS = {
  watering: Droplets,
  fertilizing: Sparkles,
  pruning: Scissors,
  repotting: Layers,
  other: Sprout,
};

const ACTIVITY_COLORS = {
  watering: 'bg-sky-50/90 text-sky-700 border-sky-200/80 dark:bg-sky-950/50 dark:text-sky-300 dark:border-sky-800/50',
  fertilizing: 'bg-amber-50/90 text-amber-700 border-amber-200/80 dark:bg-amber-950/50 dark:text-amber-300 dark:border-amber-800/50',
  pruning: 'bg-[#EDF5EF] text-[#27834A] border-[#A8CDB4]/70 dark:bg-botanical-900/70 dark:text-emerald-300 dark:border-botanical-700',
  repotting: 'bg-purple-50/90 text-purple-700 border-purple-200/80 dark:bg-purple-950/50 dark:text-purple-300 dark:border-purple-800/50',
  other: 'bg-stone-100/90 text-stone-700 border-stone-200 dark:bg-botanical-900 dark:text-sage-200',
};

export default function GardenPage() {
  const [stats, setStats] = useState(null);
  const [reminders, setReminders] = useState([]);
  const [plants, setPlants] = useState([]);
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState('');
  const [locationFilter, setLocationFilter] = useState('');

  // Modals & Drawers
  const [isAddModalOpen, setIsAddModalOpen] = useState(false);
  const [selectedPlantId, setSelectedPlantId] = useState(null);
  const [plantDetail, setPlantDetail] = useState(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [activeTab, setActiveTab] = useState('overview'); // overview, logs, schedules

  // Edit Plant State
  const [isEditingPlant, setIsEditingPlant] = useState(false);
  const [editForm, setEditForm] = useState({ nickname: '', quantity: 1, location: '', notes: '' });

  // Delete Plant Confirm
  const [plantToDelete, setPlantToDelete] = useState(null);

  // New Care Log Form
  const [isAddingLog, setIsAddingLog] = useState(false);
  const [logForm, setLogForm] = useState({ activity_type: 'watering', notes: '' });

  // New Care Schedule Form
  const [isAddingSchedule, setIsAddingSchedule] = useState(false);
  const [schedForm, setSchedForm] = useState({
    activity_type: 'watering',
    frequency_days: 7,
    next_due_date: new Date(Date.now() + 7 * 86400000).toISOString().split('T')[0],
    notes: '',
  });

  // Herb Catalog Picker for Add Plant
  const [catalogHerbs, setCatalogHerbs] = useState([]);
  const [addForm, setAddForm] = useState({
    herb_id: '',
    nickname: '',
    quantity: 1,
    location: '',
    notes: '',
    photoFile: null,
  });
  const [addLoading, setAddLoading] = useState(false);

  // Botanical Monograph Drawer (linked Herb)
  const [catalogHerbDetail, setCatalogHerbDetail] = useState(null);
  const [catalogDrawerOpen, setCatalogDrawerOpen] = useState(false);

  // Success Banner
  const [bannerMsg, setBannerMsg] = useState('');

  const triggerBanner = (msg) => {
    setBannerMsg(msg);
    setTimeout(() => setBannerMsg(''), 3500);
  };

  const loadDashboardData = async () => {
    try {
      const [statsData, remindersData, plantsData] = await Promise.all([
        getGardenStats(),
        getGardenReminders(),
        getGardenPlants({ q: searchQuery, location: locationFilter }),
      ]);
      setStats(statsData);
      setReminders(remindersData);
      setPlants(plantsData.items);
    } catch (err) {
      console.error('Failed to load garden overview:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadDashboardData();
  }, [searchQuery, locationFilter]);

  useEffect(() => {
    getHerbs({ page: 1, pageSize: 60 })
      .then((data) => {
        setCatalogHerbs(data.items || []);
      })
      .catch(() => {});
  }, []);

  const openPlantDetail = async (id) => {
    setSelectedPlantId(id);
    setDetailLoading(true);
    setActiveTab('overview');
    try {
      const data = await getGardenPlantById(id);
      setPlantDetail(data);
      setEditForm({
        nickname: data.nickname || '',
        quantity: data.quantity || 1,
        location: data.location || '',
        notes: data.notes || '',
      });
    } catch (err) {
      console.error('Failed to load plant detail:', err);
    } finally {
      setDetailLoading(false);
    }
  };

  const closePlantDetail = () => {
    setSelectedPlantId(null);
    setPlantDetail(null);
    setIsEditingPlant(false);
    setIsAddingLog(false);
    setIsAddingSchedule(false);
  };

  const handleAddPlantSubmit = async (e) => {
    e.preventDefault();
    if (!addForm.herb_id) return;
    setAddLoading(true);
    try {
      const newPlant = await addGardenPlant({
        herb_id: parseInt(addForm.herb_id),
        nickname: addForm.nickname || undefined,
        quantity: parseInt(addForm.quantity) || 1,
        location: addForm.location || undefined,
        notes: addForm.notes || undefined,
      });

      if (addForm.photoFile) {
        await uploadPlantPhoto(newPlant.id, addForm.photoFile);
      }

      setIsAddModalOpen(false);
      setAddForm({ herb_id: '', nickname: '', quantity: 1, location: '', notes: '', photoFile: null });
      triggerBanner('New medicinal plant successfully added to your garden!');
      loadDashboardData();
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to add plant.');
    } finally {
      setAddLoading(false);
    }
  };

  const handleUpdatePlantSubmit = async (e) => {
    e.preventDefault();
    if (!plantDetail) return;
    try {
      const updated = await updateGardenPlant(plantDetail.id, {
        nickname: editForm.nickname,
        quantity: parseInt(editForm.quantity) || 1,
        location: editForm.location,
        notes: editForm.notes,
      });
      setPlantDetail((prev) => ({ ...prev, ...updated }));
      setIsEditingPlant(false);
      triggerBanner('Plant details updated.');
      loadDashboardData();
    } catch {
      alert('Failed to update plant.');
    }
  };

  const handleDeletePlant = async () => {
    if (!plantToDelete) return;
    try {
      await deleteGardenPlant(plantToDelete.id);
      setPlantToDelete(null);
      closePlantDetail();
      triggerBanner('Plant removed from garden.');
      loadDashboardData();
    } catch {
      alert('Failed to delete plant.');
    }
  };

  const handlePhotoUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file || !plantDetail) return;
    try {
      const updated = await uploadPlantPhoto(plantDetail.id, file);
      setPlantDetail((prev) => ({
        ...prev,
        image_url: updated.image_url,
        thumbnail_url: updated.thumbnail_url,
      }));
      triggerBanner('Plant photograph updated.');
      loadDashboardData();
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to upload photo.');
    }
  };

  const handleAddLogSubmit = async (e) => {
    e.preventDefault();
    if (!plantDetail) return;
    try {
      const newLog = await addPlantCareLog(plantDetail.id, {
        activity_type: logForm.activity_type,
        notes: logForm.notes,
      });
      setPlantDetail((prev) => ({
        ...prev,
        care_logs: [newLog, ...(prev.care_logs || [])],
      }));
      setIsAddingLog(false);
      setLogForm({ activity_type: 'watering', notes: '' });
      triggerBanner('Care activity recorded.');
      loadDashboardData();
    } catch {
      alert('Failed to record care activity.');
    }
  };

  const handleDeleteLog = async (logId) => {
    try {
      await deletePlantCareLog(logId);
      setPlantDetail((prev) => ({
        ...prev,
        care_logs: prev.care_logs.filter((l) => l.id !== logId),
      }));
      loadDashboardData();
    } catch {
      alert('Failed to delete log.');
    }
  };

  const handleAddScheduleSubmit = async (e) => {
    e.preventDefault();
    if (!plantDetail) return;
    try {
      const newSched = await addPlantSchedule(plantDetail.id, {
        activity_type: schedForm.activity_type,
        frequency_days: parseInt(schedForm.frequency_days) || undefined,
        next_due_date: new Date(schedForm.next_due_date).toISOString(),
        notes: schedForm.notes,
      });
      setPlantDetail((prev) => ({
        ...prev,
        care_schedules: [...(prev.care_schedules || []), newSched],
      }));
      setIsAddingSchedule(false);
      triggerBanner('Care schedule created.');
      loadDashboardData();
    } catch {
      alert('Failed to create schedule.');
    }
  };

  const handleDeleteSchedule = async (schedId) => {
    try {
      await deletePlantSchedule(schedId);
      setPlantDetail((prev) => ({
        ...prev,
        care_schedules: prev.care_schedules.filter((s) => s.id !== schedId),
      }));
      loadDashboardData();
    } catch {
      alert('Failed to delete schedule.');
    }
  };

  const handleCompleteTask = async (schedId) => {
    try {
      await completeScheduleTask(schedId, 'Completed via Quick Action', true);
      triggerBanner('Care task marked as completed!');
      loadDashboardData();
      if (plantDetail) {
        const freshDetail = await getGardenPlantById(plantDetail.id);
        setPlantDetail(freshDetail);
      }
    } catch {
      alert('Failed to complete task.');
    }
  };

  const openBotanicalDrawer = async (herbId) => {
    try {
      const h = await getHerbById(herbId);
      setCatalogHerbDetail(h);
      setCatalogDrawerOpen(true);
    } catch {
      alert('Could not load catalog monograph.');
    }
  };

  return (
    <div className="space-y-6 max-w-7xl mx-auto pb-8">
      <PageHeader
        title="Personal Herb Garden"
        description="Cultivate medicinal plants, log watering and fertilizing sessions, manage care schedules, and keep track of upcoming reminders."
        badge={<Badge variant="botanical">Personal Collection</Badge>}
        actions={
          <Button icon={Plus} onClick={() => setIsAddModalOpen(true)}>
            Add Plant
          </Button>
        }
      />

      {bannerMsg && (
        <div className="p-3.5 glass-tint-emerald text-[#174C35] dark:text-emerald-200 rounded-2xl text-xs sm:text-sm font-semibold flex items-center space-x-2">
          <CheckCircle2 className="w-5 h-5 text-[#27834A] flex-shrink-0" />
          <span>{bannerMsg}</span>
        </div>
      )}

      {/* 1. Garden Overview Metrics */}
      {stats && (
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          <StatCard
            icon={Sprout}
            label="Total Plants"
            value={stats.total_plants}
            hint="In active collection"
            tone="emerald"
          />
          <StatCard
            icon={Layers}
            label="Botanical Species"
            value={stats.total_species}
            hint="Distinct herbs grown"
            tone="forest"
          />
          <StatCard
            icon={AlertTriangle}
            label="Overdue Tasks"
            value={stats.overdue_tasks_count}
            hint={stats.overdue_tasks_count > 0 ? 'Needs attention' : 'All caught up'}
            tone={stats.overdue_tasks_count > 0 ? 'rose' : 'emerald'}
          />
          <StatCard
            icon={Calendar}
            label="Care Logs (Month)"
            value={stats.care_logs_this_month}
            hint="Recorded activities"
            tone="sky"
          />
        </div>
      )}

      {/* 2. Upcoming & Overdue Reminders Timeline/Cards */}
      {reminders.length > 0 && (
        <Card className="border-amber-200/80 dark:border-amber-800/40 bg-amber-50/45 dark:bg-amber-950/25">
          <CardHeader className="pb-2">
            <div className="flex items-center justify-between gap-2">
              <div className="flex items-center space-x-2 text-amber-950 dark:text-amber-200">
                <Clock className="w-5 h-5 text-amber-600" />
                <CardTitle className="text-base">Upcoming & Overdue Care Reminders</CardTitle>
              </div>
              <Badge variant="warning">{reminders.length} Pending</Badge>
            </div>
          </CardHeader>
          <CardContent className="pt-2">
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
              {reminders.map((rem) => {
                const Icon = ACTIVITY_ICONS[rem.activity_type] || Sprout;
                const formattedDate = new Date(rem.next_due_date).toLocaleDateString(undefined, {
                  month: 'short',
                  day: 'numeric',
                });

                return (
                  <div
                    key={rem.schedule_id}
                    className={`p-3.5 rounded-2xl border flex items-center justify-between space-x-3 glass-surface ${
                      rem.is_overdue ? 'border-rose-300/80 dark:border-rose-700/60' : ''
                    }`}
                  >
                    <div className="flex items-center space-x-3 min-w-0">
                      <div
                        className={`w-9 h-9 rounded-xl flex items-center justify-center flex-shrink-0 ${
                          rem.is_overdue
                            ? 'bg-rose-100 text-rose-700 dark:bg-rose-950/60 dark:text-rose-300'
                            : 'bg-[#EDF5EF] text-[#27834A] dark:bg-botanical-900 dark:text-emerald-300'
                        }`}
                      >
                        <Icon className="w-4 h-4" />
                      </div>
                      <div className="min-w-0">
                        <p className="text-xs font-bold text-[#193529] dark:text-white truncate">
                          {rem.plant_nickname || rem.herb_common_name}
                        </p>
                        <p className="text-[11px] text-[#718477] dark:text-sage-300 capitalize">
                          {rem.activity_type} •{' '}
                          <span className={rem.is_overdue ? 'text-rose-600 font-bold' : 'text-[#27834A] font-semibold'}>
                            {rem.is_overdue ? `Overdue (${formattedDate})` : `Due ${formattedDate}`}
                          </span>
                        </p>
                      </div>
                    </div>
                    <Button
                      size="sm"
                      variant="outline"
                      onClick={() => handleCompleteTask(rem.schedule_id)}
                      className="flex-shrink-0"
                    >
                      Done
                    </Button>
                  </div>
                );
              })}
            </div>
          </CardContent>
        </Card>
      )}

      {/* 3. Search and Location Filter */}
      <Card className="p-3.5 flex flex-col sm:flex-row gap-3 items-stretch sm:items-center justify-between">
        <div className="relative w-full sm:w-80">
          <Search className="w-4 h-4 text-[#718477] absolute left-3.5 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            placeholder="Search plants by name, location, species..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="w-full pl-10 pr-3.5 py-2 text-xs sm:text-sm rounded-xl border border-[#A8CDB4]/65 dark:border-botanical-700 bg-white/80 dark:bg-botanical-950/70 text-[#193529] dark:text-white focus:outline-none focus:ring-2 focus:ring-[#329B68]/35"
          />
        </div>

        <div className="flex items-center space-x-2 w-full sm:w-auto">
          <Filter className="w-4 h-4 text-[#718477] flex-shrink-0" />
          <select
            value={locationFilter}
            onChange={(e) => setLocationFilter(e.target.value)}
            aria-label="Filter plants by location"
            className="w-full sm:w-auto text-xs sm:text-sm py-2 px-3 rounded-xl border border-[#A8CDB4]/65 dark:border-botanical-700 bg-white/80 dark:bg-botanical-950/70 text-[#193529] dark:text-white focus:outline-none focus:ring-2 focus:ring-[#329B68]/35"
          >
            <option value="">All Locations</option>
            <option value="Balcony">Balcony</option>
            <option value="Kitchen">Kitchen Windowsill</option>
            <option value="Backyard">Backyard Garden</option>
            <option value="Indoor">Indoor Pot</option>
            <option value="Greenhouse">Greenhouse</option>
            <option value="Terrace">Terrace</option>
          </select>
        </div>
      </Card>

      {/* 4. Plants Grid */}
      {loading ? (
        <LoadingSkeleton count={6} />
      ) : plants.length === 0 ? (
        <EmptyState
          icon={Sprout}
          title="Your garden is empty"
          description={
            searchQuery || locationFilter
              ? 'No plants matched your search criteria.'
              : 'Add your first medicinal plant to monitor cultivation, watering, and care reminders.'
          }
          action={
            <Button icon={Plus} onClick={() => setIsAddModalOpen(true)}>
              Add Plant
            </Button>
          }
        />
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-5">
          {plants.map((plant) => {
            const uploadedImg = resolveBackendAsset(plant.thumbnail_url || plant.image_url || plant.herb?.default_image);
            const nextDueDate = plant.next_due_date
              ? new Date(plant.next_due_date).toLocaleDateString(undefined, {
                  month: 'short',
                  day: 'numeric',
                })
              : null;

            return (
              <Card
                key={plant.id}
                hover
                onClick={() => openPlantDetail(plant.id)}
                className="group overflow-hidden cursor-pointer flex flex-col"
              >
                {/* Photo Header */}
                <div className="relative h-44 bg-[#EDF5EF] dark:bg-botanical-900 overflow-hidden">
                  <BotanicalImage
                    src={uploadedImg}
                    commonName={plant.herb?.common_name || plant.nickname}
                    scientificName={plant.herb?.scientific_name}
                    alt={plant.nickname || plant.herb?.common_name}
                    className="w-full h-full"
                    imgClassName="w-full h-full object-cover group-hover:scale-105 transition-transform duration-500"
                  />
                  <div className="absolute inset-0 bg-gradient-to-t from-[#0D2B1E]/60 via-transparent to-transparent" />

                  <div className="absolute top-3 left-3 flex flex-wrap gap-1.5">
                    {plant.location && (
                      <span className="text-[10px] font-semibold px-2.5 py-1 rounded-full bg-black/45 text-white backdrop-blur-md border border-white/20 flex items-center space-x-1">
                        <MapPin className="w-3 h-3 text-[#A8CDB4]" />
                        <span>{plant.location}</span>
                      </span>
                    )}
                  </div>

                  <div className="absolute top-3 right-3">
                    <span className="text-[10px] font-bold px-2.5 py-1 rounded-full bg-white/85 text-[#174C35] backdrop-blur-md shadow-xs">
                      Qty: {plant.quantity}
                    </span>
                  </div>
                </div>

                {/* Body Content */}
                <div className="p-4 flex-1 flex flex-col justify-between space-y-3">
                  <div className="flex items-start justify-between gap-2">
                    <div className="min-w-0">
                      <h3 className="font-bold text-[#193529] dark:text-white text-base leading-tight group-hover:text-[#27834A] dark:group-hover:text-[#A8CDB4] transition-colors truncate">
                        {plant.nickname || plant.herb?.common_name}
                      </h3>
                      <p className="text-xs text-[#27834A] dark:text-[#A8CDB4] italic mt-0.5 font-serif truncate">
                        {plant.herb?.scientific_name || plant.herb?.common_name}
                      </p>
                    </div>
                    <span className="w-7 h-7 rounded-full bg-[#EDF5EF] dark:bg-botanical-900 text-[#27834A] group-hover:bg-[#27834A] group-hover:text-white flex items-center justify-center flex-shrink-0 transition-colors">
                      <ArrowUpRight className="w-3.5 h-3.5" />
                    </span>
                  </div>

                  <div className="pt-2.5 border-t border-[#174C35]/10 dark:border-botanical-800/60 flex items-center justify-between text-xs">
                    {plant.next_due_task ? (
                      <div className="flex items-center space-x-1.5 text-[#174C35] dark:text-emerald-200 bg-[#EDF5EF] dark:bg-botanical-900 px-2.5 py-1 rounded-full border border-[#A8CDB4]/50">
                        <Clock className="w-3 h-3 text-[#27834A]" />
                        <span className="capitalize text-[11px] font-semibold">
                          {plant.next_due_task}: {nextDueDate}
                        </span>
                      </div>
                    ) : (
                      <span className="text-[11px] text-[#718477] dark:text-sage-400">No active tasks</span>
                    )}
                    <span className="text-[11px] font-semibold text-[#718477] dark:text-sage-300">
                      {plant.active_schedules_count} schedules
                    </span>
                  </div>
                </div>
              </Card>
            );
          })}
        </div>
      )}

      {/* 5. Add Plant Modal */}
      <Modal
        isOpen={isAddModalOpen}
        onClose={() => setIsAddModalOpen(false)}
        title="Add Medicinal Plant to Garden"
      >
        <form onSubmit={handleAddPlantSubmit} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-[#193529] dark:text-sage-200 mb-1.5">
              Select Botanical Species (60-Species Catalog) *
            </label>
            <select
              required
              value={addForm.herb_id}
              onChange={(e) => setAddForm({ ...addForm, herb_id: e.target.value })}
              className="w-full text-xs sm:text-sm py-2.5 px-3.5 rounded-xl border border-[#A8CDB4]/70 dark:border-botanical-700 bg-white/85 dark:bg-botanical-950/75 text-[#193529] dark:text-white focus:outline-none focus:ring-2 focus:ring-[#329B68]/35"
            >
              <option value="">-- Choose an Herb --</option>
              {catalogHerbs.map((h) => (
                <option key={h.id} value={h.id}>
                  {h.common_name} ({h.scientific_name || 'Species'} - {h.family})
                </option>
              ))}
            </select>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <Input
              label="Custom Nickname (Optional)"
              placeholder="e.g. My Balcony Tulsi"
              value={addForm.nickname}
              onChange={(e) => setAddForm({ ...addForm, nickname: e.target.value })}
            />
            <Input
              label="Quantity"
              type="number"
              min="1"
              max="500"
              value={addForm.quantity}
              onChange={(e) => setAddForm({ ...addForm, quantity: e.target.value })}
            />
          </div>

          <Input
            label="Location in Home / Garden"
            placeholder="e.g. Balcony, Kitchen Windowsill, Herb Bed 1"
            value={addForm.location}
            onChange={(e) => setAddForm({ ...addForm, location: e.target.value })}
          />

          <div>
            <label className="block text-xs font-semibold text-[#193529] dark:text-sage-200 mb-1.5">
              Personal Cultivation Notes
            </label>
            <textarea
              rows={2}
              placeholder="e.g. Grown from cuttings; prefers morning sunlight and well-draining soil."
              value={addForm.notes}
              onChange={(e) => setAddForm({ ...addForm, notes: e.target.value })}
              className="w-full text-xs sm:text-sm py-2 px-3 rounded-xl border border-[#A8CDB4]/70 dark:border-botanical-700 bg-white/85 dark:bg-botanical-950/75 focus:outline-none focus:ring-2 focus:ring-[#329B68]/35"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-[#193529] dark:text-sage-200 mb-1.5">
              Optional Plant Photograph
            </label>
            <input
              type="file"
              accept="image/jpeg,image/png,image/webp"
              onChange={(e) => setAddForm({ ...addForm, photoFile: e.target.files?.[0] || null })}
              className="text-xs text-[#718477] file:mr-2.5 file:py-1.5 file:px-3.5 file:rounded-xl file:border-0 file:text-xs file:font-semibold file:bg-[#EDF5EF] file:text-[#174C35] hover:file:bg-[#DCECE0]"
            />
          </div>

          <div className="pt-3 border-t border-[#174C35]/10 flex justify-end space-x-2">
            <Button variant="outline" type="button" onClick={() => setIsAddModalOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" loading={addLoading}>
              Save to Garden
            </Button>
          </div>
        </form>
      </Modal>

      {/* 6. Plant Detail Modal */}
      {selectedPlantId && (
        <Modal
          isOpen={true}
          onClose={closePlantDetail}
          title={plantDetail?.nickname || plantDetail?.herb?.common_name || 'Plant Details'}
          maxWidth="max-w-3xl"
        >
          {detailLoading || !plantDetail ? (
            <LoadingSkeleton count={3} />
          ) : (
            <div className="space-y-5">
              {/* Plant Banner Header */}
              <div className="flex flex-col sm:flex-row items-center gap-4 p-4 rounded-2xl glass-tint-emerald">
                <div className="relative w-24 h-24 rounded-2xl bg-[#EDF5EF] overflow-hidden flex-shrink-0 shadow-sm border border-white/70">
                  <BotanicalImage
                    src={resolveBackendAsset(plantDetail.thumbnail_url || plantDetail.image_url || plantDetail.herb?.default_image)}
                    commonName={plantDetail.herb?.common_name || plantDetail.nickname}
                    className="w-full h-full"
                  />
                  <label className="absolute inset-0 bg-[#0D2B1E]/55 text-white flex items-center justify-center opacity-0 hover:opacity-100 transition-opacity cursor-pointer text-[10px] font-semibold">
                    <Camera className="w-4 h-4 mr-1" />
                    Change
                    <input
                      type="file"
                      accept="image/jpeg,image/png,image/webp"
                      onChange={handlePhotoUpload}
                      className="hidden"
                    />
                  </label>
                </div>

                <div className="flex-1 text-center sm:text-left min-w-0">
                  <div className="flex flex-wrap items-center justify-center sm:justify-start gap-2">
                    <h2 className="text-lg font-extrabold text-[#174C35] dark:text-white">
                      {plantDetail.nickname || plantDetail.herb?.common_name}
                    </h2>
                    {plantDetail.nickname && (
                      <Badge variant="sage" size="sm">
                        {plantDetail.herb?.common_name}
                      </Badge>
                    )}
                  </div>
                  <p className="text-xs text-[#27834A] dark:text-[#A8CDB4] italic font-serif mt-0.5">
                    {plantDetail.herb?.scientific_name} ({plantDetail.herb?.family})
                  </p>
                  <div className="flex flex-wrap items-center justify-center sm:justify-start gap-3 mt-2 text-xs text-[#718477] dark:text-sage-300">
                    <span className="flex items-center space-x-1">
                      <MapPin className="w-3.5 h-3.5 text-[#27834A]" />
                      <span>{plantDetail.location || 'Unspecified location'}</span>
                    </span>
                    <span>•</span>
                    <span>Quantity: {plantDetail.quantity}</span>
                  </div>
                </div>

                {plantDetail.herb && (
                  <Button
                    size="sm"
                    variant="outline"
                    icon={ExternalLink}
                    onClick={() => openBotanicalDrawer(plantDetail.herb.id)}
                    className="flex-shrink-0"
                  >
                    Botanical Monograph
                  </Button>
                )}
              </div>

              {/* Detail Navigation Tabs */}
              <div className="flex border-b border-[#174C35]/10 dark:border-botanical-800 space-x-5 text-xs font-semibold">
                <button
                  onClick={() => setActiveTab('overview')}
                  className={`pb-2.5 transition-colors border-b-2 ${
                    activeTab === 'overview'
                      ? 'border-[#27834A] text-[#174C35] dark:text-white font-bold'
                      : 'border-transparent text-[#718477] hover:text-[#193529]'
                  }`}
                >
                  Overview & Notes
                </button>
                <button
                  onClick={() => setActiveTab('logs')}
                  className={`pb-2.5 transition-colors border-b-2 flex items-center space-x-1.5 ${
                    activeTab === 'logs'
                      ? 'border-[#27834A] text-[#174C35] dark:text-white font-bold'
                      : 'border-transparent text-[#718477] hover:text-[#193529]'
                  }`}
                >
                  <span>Care History</span>
                  <span className="text-[10px] px-1.5 py-0.5 rounded-full bg-[#EDF5EF] dark:bg-botanical-900 text-[#27834A]">
                    {plantDetail.care_logs?.length || 0}
                  </span>
                </button>
                <button
                  onClick={() => setActiveTab('schedules')}
                  className={`pb-2.5 transition-colors border-b-2 flex items-center space-x-1.5 ${
                    activeTab === 'schedules'
                      ? 'border-[#27834A] text-[#174C35] dark:text-white font-bold'
                      : 'border-transparent text-[#718477] hover:text-[#193529]'
                  }`}
                >
                  <span>Care Schedules</span>
                  <span className="text-[10px] px-1.5 py-0.5 rounded-full bg-[#EDF5EF] dark:bg-botanical-900 text-[#27834A]">
                    {plantDetail.care_schedules?.length || 0}
                  </span>
                </button>
              </div>

              {/* Tab 1: Overview */}
              {activeTab === 'overview' && (
                <div className="space-y-4 pt-1">
                  {isEditingPlant ? (
                    <form onSubmit={handleUpdatePlantSubmit} className="space-y-3 p-4 glass-surface rounded-2xl">
                      <h4 className="text-xs font-bold text-[#174C35] dark:text-white uppercase tracking-wider">
                        Edit Plant Information
                      </h4>
                      <div className="grid grid-cols-2 gap-3">
                        <Input
                          label="Nickname"
                          value={editForm.nickname}
                          onChange={(e) => setEditForm({ ...editForm, nickname: e.target.value })}
                        />
                        <Input
                          label="Quantity"
                          type="number"
                          value={editForm.quantity}
                          onChange={(e) => setEditForm({ ...editForm, quantity: e.target.value })}
                        />
                      </div>
                      <Input
                        label="Location"
                        value={editForm.location}
                        onChange={(e) => setEditForm({ ...editForm, location: e.target.value })}
                      />
                      <div>
                        <label className="block text-xs font-semibold text-[#193529] dark:text-sage-200 mb-1">
                          Notes
                        </label>
                        <textarea
                          rows={3}
                          value={editForm.notes}
                          onChange={(e) => setEditForm({ ...editForm, notes: e.target.value })}
                          className="w-full text-xs sm:text-sm py-2 px-3 rounded-xl border border-[#A8CDB4]/70 bg-white/85 dark:bg-botanical-950/75"
                        />
                      </div>
                      <div className="flex justify-end space-x-2 pt-2">
                        <Button variant="outline" size="sm" type="button" onClick={() => setIsEditingPlant(false)}>
                          Cancel
                        </Button>
                        <Button size="sm" type="submit">
                          Save Changes
                        </Button>
                      </div>
                    </form>
                  ) : (
                    <div className="space-y-3">
                      <div className="p-4 glass-surface rounded-2xl text-xs space-y-2.5">
                        <div className="flex justify-between items-center">
                          <span className="text-[#718477] dark:text-sage-400">Date Added / Planted:</span>
                          <span className="font-bold text-[#193529] dark:text-white">
                            {plantDetail.date_planted
                              ? new Date(plantDetail.date_planted).toLocaleDateString()
                              : 'Not recorded'}
                          </span>
                        </div>
                        <div className="flex justify-between items-center">
                          <span className="text-[#718477] dark:text-sage-400">Cultivation Location:</span>
                          <span className="font-bold text-[#193529] dark:text-white">
                            {plantDetail.location || 'General Garden'}
                          </span>
                        </div>
                        <div className="flex justify-between items-center">
                          <span className="text-[#718477] dark:text-sage-400">Specimen Count:</span>
                          <span className="font-bold text-[#193529] dark:text-white">
                            {plantDetail.quantity} plant(s)
                          </span>
                        </div>
                      </div>

                      {plantDetail.notes && (
                        <div className="p-4 glass-surface rounded-2xl text-xs">
                          <p className="font-bold text-[#174C35] dark:text-white mb-1">Personal Notes:</p>
                          <p className="text-[#718477] dark:text-sage-300 leading-relaxed whitespace-pre-wrap">
                            {plantDetail.notes}
                          </p>
                        </div>
                      )}

                      <div className="pt-2 flex justify-between items-center">
                        <Button
                          variant="outline"
                          size="sm"
                          icon={Edit2}
                          onClick={() => setIsEditingPlant(true)}
                        >
                          Edit Details
                        </Button>

                        <Button
                          variant="ghost"
                          size="sm"
                          className="text-rose-600 hover:bg-rose-50 hover:text-rose-700"
                          icon={Trash2}
                          onClick={() => setPlantToDelete(plantDetail)}
                        >
                          Delete Plant
                        </Button>
                      </div>
                    </div>
                  )}
                </div>
              )}

              {/* Tab 2: Care History */}
              {activeTab === 'logs' && (
                <div className="space-y-4 pt-1">
                  <div className="flex justify-between items-center">
                    <p className="text-xs text-[#718477] dark:text-sage-300">
                      Record watering, fertilizing, pruning, and repotting sessions.
                    </p>
                    <Button size="sm" icon={Plus} onClick={() => setIsAddingLog(!isAddingLog)}>
                      {isAddingLog ? 'Cancel' : 'Record Activity'}
                    </Button>
                  </div>

                  {isAddingLog && (
                    <form onSubmit={handleAddLogSubmit} className="p-4 glass-tint-emerald rounded-2xl space-y-3">
                      <h4 className="text-xs font-bold text-[#174C35] dark:text-white uppercase tracking-wider">
                        Record Care Activity
                      </h4>
                      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                        <div>
                          <label className="block text-xs font-semibold text-[#193529] dark:text-sage-200 mb-1">
                            Activity Type
                          </label>
                          <select
                            value={logForm.activity_type}
                            onChange={(e) => setLogForm({ ...logForm, activity_type: e.target.value })}
                            className="w-full text-xs py-2 px-3 rounded-xl border border-[#A8CDB4]/70 bg-white/90 dark:bg-botanical-950/80"
                          >
                            <option value="watering">Watering</option>
                            <option value="fertilizing">Fertilizing</option>
                            <option value="pruning">Pruning</option>
                            <option value="repotting">Repotting</option>
                            <option value="other">Other</option>
                          </select>
                        </div>
                        <div>
                          <label className="block text-xs font-semibold text-[#193529] dark:text-sage-200 mb-1">
                            Notes (Optional)
                          </label>
                          <input
                            type="text"
                            placeholder="e.g. 250ml water + organic compost"
                            value={logForm.notes}
                            onChange={(e) => setLogForm({ ...logForm, notes: e.target.value })}
                            className="w-full text-xs py-2 px-3 rounded-xl border border-[#A8CDB4]/70 bg-white/90 dark:bg-botanical-950/80"
                          />
                        </div>
                      </div>
                      <div className="flex justify-end">
                        <Button size="sm" type="submit">Save Activity</Button>
                      </div>
                    </form>
                  )}

                  {plantDetail.care_logs?.length === 0 ? (
                    <p className="text-xs text-[#718477] py-6 text-center">No care activities recorded yet.</p>
                  ) : (
                    <div className="space-y-2 max-h-72 overflow-y-auto botanical-scroll pr-1">
                      {plantDetail.care_logs.map((log) => {
                        const Icon = ACTIVITY_ICONS[log.activity_type] || Sprout;
                        const badgeColor =
                          ACTIVITY_COLORS[log.activity_type] ||
                          'bg-[#EDF5EF] text-[#174C35] border-[#A8CDB4]';
                        return (
                          <div
                            key={log.id}
                            className="p-3 glass-surface rounded-2xl flex items-center justify-between space-x-3 text-xs"
                          >
                            <div className="flex items-center space-x-3 min-w-0">
                              <span
                                className={`px-2.5 py-1 rounded-full border text-[11px] font-semibold capitalize flex items-center flex-shrink-0 ${badgeColor}`}
                              >
                                <Icon className="w-3 h-3 mr-1" />
                                {log.activity_type}
                              </span>
                              <div className="min-w-0">
                                <span className="font-bold text-[#193529] dark:text-white">
                                  {new Date(log.activity_date).toLocaleString(undefined, {
                                    month: 'short',
                                    day: 'numeric',
                                    hour: '2-digit',
                                    minute: '2-digit',
                                  })}
                                </span>
                                {log.notes && (
                                  <p className="text-[#718477] dark:text-sage-300 mt-0.5 truncate">{log.notes}</p>
                                )}
                              </div>
                            </div>
                            <button
                              onClick={() => handleDeleteLog(log.id)}
                              className="text-[#718477] hover:text-rose-600 p-1.5 rounded-lg"
                              title="Delete entry"
                              aria-label="Delete care log"
                            >
                              <Trash2 className="w-3.5 h-3.5" />
                            </button>
                          </div>
                        );
                      })}
                    </div>
                  )}
                </div>
              )}

              {/* Tab 3: Care Schedules */}
              {activeTab === 'schedules' && (
                <div className="space-y-4 pt-1">
                  <div className="flex justify-between items-center">
                    <p className="text-xs text-[#718477] dark:text-sage-300">
                      Configure user-defined recurring care reminders.
                    </p>
                    <Button size="sm" icon={Plus} onClick={() => setIsAddingSchedule(!isAddingSchedule)}>
                      {isAddingSchedule ? 'Cancel' : 'Set Schedule'}
                    </Button>
                  </div>

                  {isAddingSchedule && (
                    <form onSubmit={handleAddScheduleSubmit} className="p-4 glass-tint-emerald rounded-2xl space-y-3">
                      <h4 className="text-xs font-bold text-[#174C35] dark:text-white uppercase tracking-wider">
                        Configure Schedule
                      </h4>
                      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                        <div>
                          <label className="block text-xs font-semibold text-[#193529] dark:text-sage-200 mb-1">
                            Activity
                          </label>
                          <select
                            value={schedForm.activity_type}
                            onChange={(e) => setSchedForm({ ...schedForm, activity_type: e.target.value })}
                            className="w-full text-xs py-2 px-3 rounded-xl border border-[#A8CDB4]/70 bg-white/90 dark:bg-botanical-950/80"
                          >
                            <option value="watering">Watering</option>
                            <option value="fertilizing">Fertilizing</option>
                            <option value="pruning">Pruning</option>
                            <option value="repotting">Repotting</option>
                            <option value="other">Other</option>
                          </select>
                        </div>
                        <div>
                          <label className="block text-xs font-semibold text-[#193529] dark:text-sage-200 mb-1">
                            Interval (Days)
                          </label>
                          <input
                            type="number"
                            min="1"
                            max="365"
                            placeholder="e.g. 7"
                            value={schedForm.frequency_days}
                            onChange={(e) => setSchedForm({ ...schedForm, frequency_days: e.target.value })}
                            className="w-full text-xs py-2 px-3 rounded-xl border border-[#A8CDB4]/70 bg-white/90 dark:bg-botanical-950/80"
                          />
                        </div>
                        <div>
                          <label className="block text-xs font-semibold text-[#193529] dark:text-sage-200 mb-1">
                            First Due Date
                          </label>
                          <input
                            type="date"
                            value={schedForm.next_due_date}
                            onChange={(e) => setSchedForm({ ...schedForm, next_due_date: e.target.value })}
                            className="w-full text-xs py-2 px-3 rounded-xl border border-[#A8CDB4]/70 bg-white/90 dark:bg-botanical-950/80"
                          />
                        </div>
                      </div>
                      <div>
                        <label className="block text-xs font-semibold text-[#193529] dark:text-sage-200 mb-1">
                          Notes
                        </label>
                        <input
                          type="text"
                          placeholder="e.g. Keep soil moderately moist"
                          value={schedForm.notes}
                          onChange={(e) => setSchedForm({ ...schedForm, notes: e.target.value })}
                          className="w-full text-xs py-2 px-3 rounded-xl border border-[#A8CDB4]/70 bg-white/90 dark:bg-botanical-950/80"
                        />
                      </div>
                      <div className="flex justify-end">
                        <Button size="sm" type="submit">Create Schedule</Button>
                      </div>
                    </form>
                  )}

                  {plantDetail.care_schedules?.length === 0 ? (
                    <p className="text-xs text-[#718477] py-6 text-center">No care schedules configured.</p>
                  ) : (
                    <div className="space-y-2">
                      {plantDetail.care_schedules.map((sched) => {
                        const Icon = ACTIVITY_ICONS[sched.activity_type] || Sprout;
                        const formattedDue = new Date(sched.next_due_date).toLocaleDateString(undefined, {
                          month: 'short',
                          day: 'numeric',
                        });
                        const isOverdue = new Date(sched.next_due_date) < new Date();

                        return (
                          <div
                            key={sched.id}
                            className="p-3.5 glass-surface rounded-2xl flex items-center justify-between space-x-3 text-xs"
                          >
                            <div className="flex items-center space-x-3">
                              <div className="w-9 h-9 rounded-xl bg-[#EDF5EF] dark:bg-botanical-900 flex items-center justify-center text-[#27834A] flex-shrink-0">
                                <Icon className="w-4 h-4" />
                              </div>
                              <div>
                                <span className="font-bold text-[#193529] dark:text-white capitalize">
                                  {sched.activity_type}
                                </span>
                                <span className="text-[#718477] dark:text-sage-400 ml-2">
                                  {sched.frequency_days ? `Every ${sched.frequency_days} days` : 'One-time'}
                                </span>
                                <p className="text-[11px] text-[#718477] dark:text-sage-300 mt-0.5">
                                  Next due:{' '}
                                  <strong className={isOverdue ? 'text-rose-600' : 'text-[#27834A]'}>
                                    {formattedDue}
                                  </strong>
                                </p>
                              </div>
                            </div>
                            <div className="flex items-center space-x-2">
                              <Button
                                size="sm"
                                variant="outline"
                                onClick={() => handleCompleteTask(sched.id)}
                              >
                                Done
                              </Button>
                              <button
                                onClick={() => handleDeleteSchedule(sched.id)}
                                className="text-[#718477] hover:text-rose-600 p-1.5"
                                title="Delete schedule"
                                aria-label="Delete schedule"
                              >
                                <Trash2 className="w-3.5 h-3.5" />
                              </button>
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  )}
                </div>
              )}
            </div>
          )}
        </Modal>
      )}

      <ConfirmationDialog
        isOpen={Boolean(plantToDelete)}
        onClose={() => setPlantToDelete(null)}
        onConfirm={handleDeletePlant}
        title="Remove Plant from Garden?"
        message={`Are you sure you want to remove "${plantToDelete?.nickname || plantToDelete?.herb?.common_name}"? All associated care activity history and reminder schedules will also be removed.`}
        confirmText="Remove Plant"
        danger
      />

      <HerbDrawer
        herb={catalogHerbDetail}
        isOpen={catalogDrawerOpen}
        onClose={() => setCatalogDrawerOpen(false)}
      />
    </div>
  );
}
