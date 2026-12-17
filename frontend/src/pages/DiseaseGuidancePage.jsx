import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Search,
  Sparkles,
  AlertTriangle,
  CheckCircle2,
  ExternalLink,
  BookOpen,
  Sprout,
  Droplets,
  HelpCircle,
  Activity,
} from 'lucide-react';
import PageHeader from '../components/ui/PageHeader';
import Button from '../components/ui/Button';
import Card, { CardHeader, CardContent } from '../components/ui/Card';
import Badge from '../components/ui/Badge';
import EmptyState from '../components/ui/EmptyState';
import LoadingSkeleton from '../components/ui/LoadingSkeleton';
import BotanicalImage from '../components/ui/BotanicalImage';
import HerbDrawer from '../components/herbs/HerbDrawer';
import { getGuidanceTopics, searchGuidance } from '../services/guidance';
import { getHerbById } from '../services/herbs';

function getCategoryBadgeVariant(category = '') {
  const lower = category.toLowerCase();
  if (lower.includes('fungal') || lower.includes('blight')) return 'warning';
  if (lower.includes('pest') || lower.includes('insect')) return 'danger';
  if (lower.includes('soil') || lower.includes('moisture')) return 'info';
  return 'botanical';
}

export default function DiseaseGuidancePage() {
  const navigate = useNavigate();
  const [topics, setTopics] = useState([]);
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState('');
  const [categoryFilter, setCategoryFilter] = useState('');

  // Selected Herb for Monograph Drawer
  const [selectedHerb, setSelectedHerb] = useState(null);
  const [drawerOpen, setDrawerOpen] = useState(false);

  useEffect(() => {
    fetchTopics();
  }, []);

  const fetchTopics = async () => {
    setLoading(true);
    try {
      const data = await getGuidanceTopics();
      setTopics(data);
    } catch (err) {
      console.error('Failed to load plant health topics:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleSearchSubmit = async (e) => {
    e.preventDefault();
    if (!searchQuery.trim()) {
      fetchTopics();
      return;
    }
    setLoading(true);
    try {
      const resp = await searchGuidance(searchQuery.trim());
      setTopics(resp.results);
    } catch (err) {
      console.error('Plant guidance search failed:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleOpenHerb = async (herbId) => {
    try {
      const h = await getHerbById(herbId);
      setSelectedHerb(h);
      setDrawerOpen(true);
    } catch {
      alert('Failed to load botanical profile.');
    }
  };

  const filteredTopics = categoryFilter
    ? topics.filter((t) => t.category.toLowerCase().includes(categoryFilter.toLowerCase()))
    : topics;

  const categories = Array.from(new Set(topics.map((t) => t.category)));

  return (
    <div className="space-y-6 max-w-7xl mx-auto pb-8">
      <PageHeader
        title="Plant Pathology & Health Guidance"
        description="Explore common plant symptoms, fungal and moisture disorders, pest pressures, and organic horticultural recovery practices for medicinal herbs."
        badge={<Badge variant="botanical">Plant Health Only</Badge>}
      />

      {/* 1. Horticultural Educational Banner */}
      <Card variant="emerald" className="p-4 sm:p-5 flex flex-col sm:flex-row items-start sm:items-center gap-4">
        <div className="w-12 h-12 rounded-2xl bg-gradient-to-br from-[#174C35] to-[#27834A] flex items-center justify-center flex-shrink-0 text-white shadow-botanical">
          <Sprout className="w-6 h-6 text-[#A8CDB4]" />
        </div>
        <div className="flex-1 text-xs sm:text-sm">
          <p className="font-bold text-[#174C35] dark:text-white mb-0.5">
            Educational Horticultural & Plant Care Guidance
          </p>
          <p className="text-[#193529]/85 dark:text-sage-200 leading-relaxed">
            FloraCure helps diagnose <strong>plant symptoms, leaf spot, powdery mildew, root rot, pests, and nutrient imbalances</strong> in medicinal herbs. It is strictly scoped to botanical health and does not offer human medical advice or replace commercial agricultural lab diagnostics.
          </p>
        </div>
      </Card>

      {/* 2. Search & Category Filter Glass Bar */}
      <Card className="p-3.5 sm:p-4 flex flex-col lg:flex-row gap-3 items-stretch lg:items-center justify-between">
        <form onSubmit={handleSearchSubmit} className="relative w-full lg:w-[420px]">
          <Search className="w-4 h-4 text-[#718477] absolute left-3.5 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            placeholder="Search symptoms (e.g., yellow leaves, spots, wilting, mildew)..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="w-full pl-10 pr-24 py-2.5 text-xs sm:text-sm rounded-xl border border-[#A8CDB4]/65 dark:border-botanical-700/70 bg-white/80 dark:bg-botanical-950/70 text-[#193529] dark:text-white focus:outline-none focus:ring-2 focus:ring-[#329B68]/35 focus:border-[#27834A]"
          />
          <button
            type="submit"
            className="absolute right-1.5 top-1/2 -translate-y-1/2 px-3.5 py-1.5 bg-gradient-to-r from-[#174C35] to-[#27834A] hover:from-[#1B5A37] hover:to-[#329B68] text-white text-xs font-semibold rounded-lg transition-all"
          >
            Search
          </button>
        </form>

        <div className="flex items-center gap-2 overflow-x-auto pb-1 lg:pb-0 botanical-scroll">
          <button
            onClick={() => setCategoryFilter('')}
            className={`text-xs px-3.5 py-2 rounded-xl font-semibold transition-all flex-shrink-0 ${
              categoryFilter === ''
                ? 'bg-gradient-to-r from-[#174C35] to-[#27834A] text-white shadow-sm'
                : 'bg-[#EDF5EF]/80 dark:bg-botanical-900/60 text-[#193529] dark:text-sage-200 hover:bg-[#DCECE0]'
            }`}
          >
            All Pathologies
          </button>
          {categories.map((cat) => (
            <button
              key={cat}
              onClick={() => setCategoryFilter(cat)}
              className={`text-xs px-3.5 py-2 rounded-xl font-semibold transition-all flex-shrink-0 ${
                categoryFilter === cat
                  ? 'bg-gradient-to-r from-[#174C35] to-[#27834A] text-white shadow-sm'
                  : 'bg-[#EDF5EF]/80 dark:bg-botanical-900/60 text-[#193529] dark:text-sage-200 hover:bg-[#DCECE0]'
              }`}
            >
              {cat}
            </button>
          ))}
        </div>
      </Card>

      {/* 3. Plant Pathology Guidance List */}
      {loading ? (
        <LoadingSkeleton count={4} />
      ) : filteredTopics.length === 0 ? (
        <EmptyState
          icon={Activity}
          title="No plant disease topics found"
          description="Try searching for common plant symptoms like 'yellow leaves', 'powdery', 'wilting', 'spots', or 'root rot'."
          action={
            <Button
              variant="outline"
              onClick={() => {
                setSearchQuery('');
                setCategoryFilter('');
                fetchTopics();
              }}
            >
              Reset Filters
            </Button>
          }
        />
      ) : (
        <div className="space-y-6">
          {filteredTopics.map((topic) => (
            <Card key={topic.id} variant="elevated" className="overflow-hidden">
              <CardHeader className="bg-[#EDF5EF]/65 dark:bg-botanical-900/60 border-b border-[#174C35]/10 dark:border-botanical-800/60 pb-4">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                  <div>
                    <Badge variant={getCategoryBadgeVariant(topic.category)} size="sm">
                      {topic.category}
                    </Badge>
                    <h3 className="text-lg sm:text-xl font-bold text-[#174C35] dark:text-white mt-2">
                      {topic.title}
                    </h3>
                    <p className="text-xs sm:text-sm text-[#718477] dark:text-sage-300 mt-1 leading-relaxed">
                      {topic.description}
                    </p>
                  </div>
                  <Button
                    size="sm"
                    variant="outline"
                    icon={Sparkles}
                    onClick={() => navigate('/assistant')}
                    className="flex-shrink-0 self-start sm:self-center"
                  >
                    Ask AI Assistant
                  </Button>
                </div>
              </CardHeader>

              <CardContent className="p-5 sm:p-6 space-y-5">
                {/* 2-column: Observed Symptoms vs Underlying Causes */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
                  <div className="p-4 bg-amber-50/70 dark:bg-amber-950/35 rounded-2xl border border-amber-200/75 dark:border-amber-800/45">
                    <p className="font-bold text-amber-950 dark:text-amber-200 mb-2 flex items-center space-x-1.5">
                      <AlertTriangle className="w-4 h-4 text-amber-600" />
                      <span>Observed Plant Symptoms</span>
                    </p>
                    <ul className="list-disc list-inside space-y-1.5 text-amber-900/90 dark:text-amber-100/85 pl-1">
                      {(topic.plant_symptoms || []).map((sym, i) => (
                        <li key={i}>{sym}</li>
                      ))}
                    </ul>
                  </div>

                  <div className="p-4 glass-surface rounded-2xl">
                    <p className="font-bold text-[#193529] dark:text-white mb-2 flex items-center space-x-1.5">
                      <HelpCircle className="w-4 h-4 text-[#27834A]" />
                      <span>Underlying Causes & Environmental Factors</span>
                    </p>
                    <ul className="list-disc list-inside space-y-1.5 text-[#718477] dark:text-sage-300 pl-1">
                      {(topic.possible_causes || []).map((cause, i) => (
                        <li key={i}>{cause}</li>
                      ))}
                    </ul>
                  </div>
                </div>

                {/* 2-column: Horticultural Management vs Prevention & Recovery */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
                  <div className="p-4 glass-tint-emerald rounded-2xl">
                    <p className="font-bold text-[#174C35] dark:text-emerald-200 mb-2 flex items-center space-x-1.5">
                      <CheckCircle2 className="w-4 h-4 text-[#27834A]" />
                      <span>Horticultural Management & Remediation</span>
                    </p>
                    <ul className="list-disc list-inside space-y-1.5 text-[#193529]/90 dark:text-emerald-100/85 pl-1">
                      {(topic.disease_management_guidance || []).map((step, i) => (
                        <li key={i}>{step}</li>
                      ))}
                    </ul>
                  </div>

                  <div className="p-4 bg-sky-50/70 dark:bg-sky-950/35 rounded-2xl border border-sky-200/75 dark:border-sky-800/45">
                    <p className="font-bold text-sky-950 dark:text-sky-200 mb-2 flex items-center space-x-1.5">
                      <Droplets className="w-4 h-4 text-sky-600" />
                      <span>Prevention & Long-Term Plant Recovery</span>
                    </p>
                    <ul className="list-disc list-inside space-y-1.5 text-sky-900/90 dark:text-sky-100/85 pl-1">
                      {(topic.prevention_and_recovery || []).map((prev, i) => (
                        <li key={i}>{prev}</li>
                      ))}
                    </ul>
                  </div>
                </div>

                {/* Relevant Medicinal Herbs from Catalog */}
                {(topic.relevant_herbs || []).length > 0 && (
                  <div className="pt-2">
                    <h4 className="text-xs font-bold uppercase tracking-wider text-[#718477] dark:text-sage-400 mb-3 flex items-center space-x-1.5">
                      <BookOpen className="w-4 h-4 text-[#27834A]" />
                      <span>
                        Commonly Prone / Cultivated Medicinal Herbs ({(topic.relevant_herbs || []).length})
                      </span>
                    </h4>

                    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3.5">
                      {(topic.relevant_herbs || []).map((h) => (
                        <div
                          key={h.id}
                          className="p-3.5 glass-surface rounded-2xl hover:border-[#329B68] transition-all flex flex-col justify-between space-y-3"
                        >
                          <div className="flex items-start space-x-3">
                            <div className="w-12 h-12 rounded-xl overflow-hidden bg-[#EDF5EF] border border-[#A8CDB4]/50 flex-shrink-0">
                              <BotanicalImage
                                src={h.default_image}
                                commonName={h.common_name}
                                scientificName={h.scientific_name}
                                className="w-full h-full"
                              />
                            </div>
                            <div className="min-w-0 flex-1">
                              <h5 className="font-bold text-[#193529] dark:text-white text-xs truncate">
                                {h.common_name}
                              </h5>
                              <p className="text-[11px] text-[#27834A] dark:text-[#A8CDB4] italic truncate">
                                {h.scientific_name}
                              </p>
                              <span className="text-[10px] text-[#718477] dark:text-sage-400">{h.family}</span>
                            </div>
                          </div>

                          <div className="p-2.5 bg-[#EDF5EF]/75 dark:bg-botanical-900/50 rounded-xl text-[11px] border border-[#A8CDB4]/35 dark:border-botanical-800">
                            <p className="font-semibold text-[#174C35] dark:text-white mb-0.5">
                              Horticultural Context:
                            </p>
                            <p className="leading-snug text-[#718477] dark:text-sage-300">
                              {h.susceptibility_context}
                            </p>
                          </div>

                          <Button
                            size="sm"
                            variant="outline"
                            icon={ExternalLink}
                            onClick={() => handleOpenHerb(h.id)}
                            className="w-full text-xs"
                          >
                            View Herb Monograph
                          </Button>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </CardContent>
            </Card>
          ))}
        </div>
      )}

      <HerbDrawer
        herb={selectedHerb}
        isOpen={drawerOpen}
        onClose={() => setDrawerOpen(false)}
      />
    </div>
  );
}
